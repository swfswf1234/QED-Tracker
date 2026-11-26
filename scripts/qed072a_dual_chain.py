"""QED-072-A A-6：同 payload 双链路对比（本地 qwen3.5-9b ↔ API 备用直连）。

一份 payload 顺序跑两条链路的三条契约（`book-query/variants@v1`、
`book-confirm/assess@v1`、`mainline-prefill/prefill@v1`），逐项记账：
契约是否一次通过、repair 次数（`calls - 1`）、耗时、输入/输出规模、结构化结果哈希，
以及两链路判定是否一致（书级 verdict 向量、权威性等级、下载建议）。

约束：
- 只做人工对比，默认测试不引用（AGENTS.md：真实调用只走人工探针）；产物落 `tmp/`（ADR 0011）。
- 本地半程经 8900 网关，留痕由网关写；API 半程直连 dashscope，留痕由本仓写
  `qed_llm_calls`（需 DB 已配置）。两半程都必须是真实调用，否则不产生对比结论。
- API 半程会消耗云端额度（QED-074 P-3 未确认），未加 `--allow-api` 时只跑本地半程。

用法：
    python scripts/qed072a_dual_chain.py --chains local
    python scripts/qed072a_dual_chain.py --chains both --allow-api

退出码：0 双链路均完成；1 有契约失败；3 前置条件不满足（未真跑）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from qed_tracker.config import llm_api_key, load_settings  # noqa: E402
from qed_tracker.main_line.advisor import MainLineAdvisor  # noqa: E402
from qed_tracker.models import BookExpectation, Candidate  # noqa: E402
from qed_tracker.providers.book_advisor import LlmBookAdvisor  # noqa: E402

REPORT = ROOT / "tmp" / "q72a_dual_report.json"

BOOK = BookExpectation(
    title="Principles of Mathematical Analysis",
    original_title="Principles of Mathematical Analysis",
    part=None,
    authors=("Walter Rudin",),
    language="en",
    publisher="McGraw-Hill",
    edition="3rd",
    year="1976",
)

CANDIDATES = [
    Candidate(
        provider_id="ia-pma-rudin-3e",
        provider="internet-archive",
        title="Principles of Mathematical Analysis",
        authors=("Walter Rudin",),
        language="en",
        publisher="McGraw-Hill",
        year="1976",
        edition="3rd",
        description="International series in pure and applied mathematics, third edition.",
    ),
    Candidate(
        provider_id="ol-calculus-stewart-8e",
        provider="open-library",
        title="Calculus: Early Transcendentals",
        authors=("James Stewart",),
        language="en",
        publisher="Cengage",
        year="2015",
        edition="8th",
        description="Standard calculus textbook for first-year undergraduates.",
    ),
    Candidate(
        provider_id="lg-pma-rudin-2e",
        provider="google-books",
        title="Principles of Mathematical Analysis",
        authors=("Walter Rudin",),
        language="en",
        publisher="McGraw-Hill",
        year="1964",
        edition="2nd",
        description="Second edition of the classic analysis text.",
    ),
]

COURSE = {"course_id": "math_analysis", "name": "数学分析", "stage": "本科低年级"}


def _advisor_kwargs(settings: Any, chain: str, engine: Any) -> dict[str, Any]:
    return {
        "api_key": llm_api_key(),
        "model": settings.llm_model,
        "base_url": settings.llm_base_url,
        "timeout": settings.llm_timeout_seconds,
        "call_budget": 4,
        "max_tokens": settings.llm_max_tokens,
        "api_select": chain,
        "gateway_url": settings.llm_gateway_url,
        "engine": engine,
    }


def _digest(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _run_chain(settings: Any, chain: str, engine: Any) -> dict[str, Any]:
    book_advisor = LlmBookAdvisor(**_advisor_kwargs(settings, chain, engine))
    mainline_advisor = MainLineAdvisor(
        **_advisor_kwargs(settings, chain, None if chain == "qed-engine" else engine)
    )
    results: dict[str, Any] = {}

    started = time.monotonic()
    try:
        queries = book_advisor.propose_queries(BOOK, variants=3)
        results["book-query"] = {
            "ok": True,
            "calls": book_advisor.calls,
            "result": queries,
            "sha": _digest(queries),
        }
    except ValueError as exc:
        results["book-query"] = {"ok": False, "error": str(exc), "calls": book_advisor.calls}
    results["book-query"]["elapsed_s"] = round(time.monotonic() - started, 1)

    started = time.monotonic()
    before = book_advisor.calls
    try:
        confirmations = book_advisor.confirm(BOOK, CANDIDATES)
        results["book-confirm"] = {
            "ok": True,
            "calls": book_advisor.calls - before,
            "verdicts": {item.provider_id: item.verdict for item in confirmations},
            "sha": _digest([(item.provider_id, item.verdict) for item in confirmations]),
        }
    except ValueError as exc:
        results["book-confirm"] = {
            "ok": False,
            "error": str(exc),
            "calls": book_advisor.calls - before,
        }
    results["book-confirm"]["elapsed_s"] = round(time.monotonic() - started, 1)

    started = time.monotonic()
    before = mainline_advisor.calls
    try:
        prefill = mainline_advisor.prefill(
            course=COURSE,
            title="数学分析原理",
            authors=["Walter Rudin"],
            language="zh",
            edition="第3版",
        )
        results["mainline-prefill"] = {
            "ok": True,
            "calls": mainline_advisor.calls - before,
            "authority": prefill["evaluation"]["authority"],
            "download": prefill["advice"]["download"],
            "text_chars": len(prefill["evaluation"]["text"]),
            "sha": _digest(prefill),
        }
    except ValueError as exc:
        results["mainline-prefill"] = {
            "ok": False,
            "error": str(exc),
            "calls": mainline_advisor.calls - before,
        }
    results["mainline-prefill"]["elapsed_s"] = round(time.monotonic() - started, 1)

    book_advisor.close()
    mainline_advisor.close()
    return {
        "chain": chain,
        "model": settings.llm_model,
        "contracts": results,
        "calls_total": sum(item.get("calls", 0) for item in results.values()),
    }


def _compare(local: dict[str, Any], api: dict[str, Any]) -> dict[str, Any]:
    verdict: dict[str, Any] = {}
    for name in ("book-query", "book-confirm", "mainline-prefill"):
        left = local["contracts"].get(name, {})
        right = api["contracts"].get(name, {})
        verdict[name] = {
            "both_ok": bool(left.get("ok")) and bool(right.get("ok")),
            "identical": left.get("sha") == right.get("sha"),
        }
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--chains", choices=("local", "both"), default="local")
    parser.add_argument(
        "--allow-api",
        action="store_true",
        help="允许 API 备用链路真实调用（会消耗云端额度，QED-074 P-3 未确认前勿用）",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    engine = None
    if settings.db_configured:
        from qed_tracker.db.engine import create_engine_for

        engine = create_engine_for(settings)

    blocks: list[str] = []
    with httpx.Client(timeout=httpx.Timeout(30.0, connect=5.0), trust_env=False) as gateway:
        try:
            health = gateway.get(f"{settings.llm_gateway_url}/api/v1/health").json()
            slot = gateway.get(f"{settings.llm_gateway_url}/api/v1/models/qwen").json()
        except Exception as exc:  # noqa: BLE001 - 前置检查失败要原样报告
            health, slot = {}, {}
            blocks.append(f"8900 网关不可达：{type(exc).__name__}: {exc}")
        print("— 前置条件 ---------------------------------------------------")
        print(f"  网关 health       : {health.get('status') or '-'}")
        print(f"  文字槽位          : source={slot.get('source')} model={slot.get('model')} ready={slot.get('ready')}")
        print(f"  本仓模式          : api_select={settings.api_select} model={settings.llm_model}")
        print(f"  API 凭证          : {'已配置' if llm_api_key() else '缺失'}")
        print(f"  DB（API 侧留痕）  : {'已配置' if settings.db_configured else '未配置'}")

    if args.chains == "both" and not args.allow_api:
        blocks.append("API 半程未授权（P-3：云端额度未确认），加 --allow-api 才真跑")
    if args.chains == "both" and not llm_api_key():
        blocks.append("API 半程缺凭证：QED_API_KEY / API_KEY 未配置")
    if blocks:
        print("\n  阻塞项：")
        for reason in blocks:
            print(f"   - {reason}")
        return 3

    local = _run_chain(settings, "qed-engine", None)
    report: dict[str, Any] = {"payload": {"book": BOOK.title, "candidates": len(CANDIDATES)}, "local": local}
    if args.chains == "both":
        report["api"] = _run_chain(settings, "local", engine)
        report["comparison"] = _compare(local, report["api"])

    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n— 逐契约记账 ------------------------------------------------")
    rows = [("local(qed-engine)", local)]
    if "api" in report:
        rows.append(("api(direct)", report["api"]))
    for label, chain in rows:
        for name, item in chain["contracts"].items():
            print(
                f"  {label:<18} {name:<18} ok={item.get('ok')} calls={item.get('calls')} "
                f"repair={max(0, item.get('calls', 0) - 1)} {item.get('elapsed_s')}s sha={item.get('sha') or '-'}"
            )
            if item.get("error"):
                print(f"      error: {item['error'][:160]}")
    if "comparison" in report:
        print("\n— 判定一致性 ------------------------------------------------")
        for name, item in report["comparison"].items():
            print(f"  {name:<18} both_ok={item['both_ok']} identical={item['identical']}")
    print(f"\n报告：{REPORT}")
    failed = any(not item.get("ok") for item in local["contracts"].values())
    if "api" in report:
        failed = failed or any(not item.get("ok") for item in report["api"]["contracts"].values())
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
