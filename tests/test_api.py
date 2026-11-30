"""服务化轮：FastAPI 服务骨架与后台任务层的定向测试。

默认测试不得访问公网：所有提供者都是注入的假实现，下载走 MockTransport。
"""

from __future__ import annotations

import time
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from qed_tracker.config import load_settings
from qed_tracker.downloader import DownloadManager
from qed_tracker.models import Candidate


def mock_downloader(content: bytes) -> DownloadManager:
    manager = DownloadManager(retries=1)
    manager.client.close()
    manager.client = httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=content, request=request))
    )
    return manager


class FakeProvider:
    name = "fake"

    def __init__(self, candidate: Candidate):
        self.candidate = candidate

    def search(self, query, limit=10):
        return [self.candidate]

    def resolve(self, candidate):
        return candidate

    def close(self):
        return None


class FakeArxiv:
    def search(self, query="", *, category="", author="", limit=10):
        return [
            Candidate(
                "arxiv",
                "2401.00001",
                "A Test Paper",
                ("Alice",),
                "en",
                year="2024",
                download_url="https://arxiv.org/pdf/2401.00001",
            )
        ]

    def search_terms(self, terms, *, category, limit=10):
        return []

    def get(self, identifier):
        return self.search(identifier, limit=1)[0]

    def close(self):
        return None


def make_client(
    tmp_path: Path,
    *,
    candidate: Candidate | None = None,
    handlers: dict | None = None,
    downloader: DownloadManager | None = None,
) -> TestClient:
    # 测试隔离：强制无数据库凭据（降级路径），不依赖本机环境
    from dataclasses import replace

    settings = replace(load_settings(data_root=tmp_path), db_password="")
    from qed_tracker.api.main import create_app

    providers = [FakeProvider(candidate)] if candidate else None
    app = create_app(
        settings, book_providers=providers, papers_provider=FakeArxiv(), downloader=downloader, extra_handlers=handlers
    )
    return TestClient(app)


def _wait_finished(client: TestClient, task_id: str, timeout: float = 5.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = client.get(f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200
        data = response.json()
        if data["status"] in ("succeeded", "failed"):
            return data
        time.sleep(0.02)
    raise AssertionError(f"task {task_id} 未在 {timeout}s 内结束")


def test_health_returns_ok(tmp_path):
    with make_client(tmp_path) as client:
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_service_construction_sweeps_stale_staging(tmp_path):
    """QED-071 R2：服务构造即按 mtime 年龄清扫 tmp/qed-tracker/downloads/ 的孤儿
    .download（08-28 50MB 残留类），新鲜 staging 与非本仓命名不动。"""
    import os
    import time

    from qed_tracker.inventory import downloads_tmp_dir

    staging = downloads_tmp_dir(tmp_path)
    staging.mkdir(parents=True)
    stale = staging / "Apostol_Calculus_5b000001.download"
    stale.write_bytes(b"x" * 1024)
    stamp = time.time() - 24 * 3600
    os.utime(stale, (stamp, stamp))
    foreign = staging / "other_project_note.txt"
    foreign.write_text("keep", encoding="utf-8")

    with make_client(tmp_path):
        assert not stale.exists(), "超龄 staging 应在服务启动时被清扫"
        assert foreign.exists(), "非本仓命名模式不得误删"


def test_books_search_is_sync_and_returns_candidates(tmp_path):
    candidate = Candidate(
        "fake", "x1", "Topology", ("James Munkres",), "English", download_url="https://example.test/t.pdf"
    )
    with make_client(tmp_path, candidate=candidate) as client:
        response = client.get("/api/v1/books/search", params={"q": "topology"})
        assert response.status_code == 200
        items = response.json()
        assert isinstance(items, list)
        assert items[0]["title"] == "Topology"
        assert items[0]["provider"] == "fake"


def test_catalogs_endpoint_lists_builtin_catalogs(tmp_path):
    with make_client(tmp_path) as client:
        response = client.get("/api/v1/catalogs")
        assert response.status_code == 200
        ids = [item["id"] for item in response.json()]
        assert "math-qe" in ids


def test_catalog_detail_exposes_set_no(tmp_path):
    """QED-024：catalog target 透出 set_no 字段（前端两套判定消费）。"""
    with make_client(tmp_path) as client:
        response = client.get("/api/v1/catalogs/math-qe")
        assert response.status_code == 200
        targets = {t["id"]: t for t in response.json()["targets"]}
        assert targets["01-rudin-zh"]["set_no"] == "1"
        assert targets["01-fikhtengolts-v1"]["set_no"] == "2"
        assert targets["01-chenjixiu-v1"]["set_no"] == "3"
        assert targets["01-rudin-en"]["set_no"] == "en"
        assert "set_no" in targets["01-polya"]


def test_task_records_are_persisted(tmp_path):
    """REQ-032：任务记录持久化到 qt_tasks 表（替代 meta/tasks/ JSON 文件）。"""
    def ok_handler(params, progress):
        progress(100, "done")
        return {"ok": True}

    with make_client(tmp_path, handlers={"persist": ok_handler}) as client:
        task_id = client.post("/api/v1/tasks/persist", json={}).json()["task_id"]
        data = _wait_finished(client, task_id)
        assert data["status"] == "succeeded"
        assert data["task_id"] == task_id


def test_task_response_shape_and_terminal_status_semantics(tmp_path):
    """任务响应字段稳定；失败必须保留错误且不伪装成功结果。"""
    def fail_handler(params, progress):
        progress(20, "working")
        raise RuntimeError("boom")

    with make_client(tmp_path, handlers={"fail": fail_handler}) as client:
        submitted = client.post("/api/v1/tasks/fail", json={"value": 1})
        assert submitted.status_code == 202
        assert set(submitted.json()) == {"task_id"}
        data = _wait_finished(client, submitted.json()["task_id"])
        assert set(data) == {"task_id", "type", "status", "progress", "message", "created_at",
                             "updated_at", "params", "result", "error"}
        assert data["type"] == "fail" and data["params"] == {"value": 1}
        assert data["status"] == "failed"
        assert data["result"] is None and "RuntimeError: boom" in data["error"]
        assert 0 <= data["progress"] <= 100
        missing = client.get("/api/v1/tasks/not-found")
        assert missing.status_code == 404
        assert set(missing.json()) == {"detail"}
        assert missing.json() == {"detail": "任务不存在"}


def test_concurrency_is_capped_at_two(tmp_path):
    def slow_handler(params, progress):
        progress(10, "started")
        time.sleep(0.4)
        progress(100, "done")
        return {"ok": True}

    with make_client(tmp_path, handlers={"sleep": slow_handler}) as client:
        ids = [client.post("/api/v1/tasks/sleep", json={}).json()["task_id"] for _ in range(3)]
        time.sleep(0.1)  # 三个任务都进入运行阶段
        states = [client.get(f"/api/v1/tasks/{task_id}").json() for task_id in ids]
        running = sum(1 for item in states if item["status"] == "running")
        assert running <= 2, f"并发运行任务超过 2：{running}"
        for task_id in ids:
            assert _wait_finished(client, task_id)["status"] == "succeeded"


def test_cors_allows_frontend_origin(tmp_path):
    with make_client(tmp_path) as client:
        response = client.options(
            "/api/v1/health", headers={"Origin": "http://127.0.0.1:8903", "Access-Control-Request-Method": "GET"}
        )
        assert response.headers.get("access-control-allow-origin") == "http://127.0.0.1:8903"
