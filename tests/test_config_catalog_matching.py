
from qed_tracker.catalog import list_catalogs, load_catalog
from qed_tracker.config import DEFAULT_SOURCES, llm_api_key, load_settings
from qed_tracker.matching import match_candidate
from qed_tracker.models import Candidate, DownloadLink, ResourceKind
from qed_tracker.providers.books import PROVIDER_TYPES


def test_load_settings_reads_qed_variables_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("QED_MODEL", "qwen-test")
    monkeypatch.setenv("QED_AXIOM_URL", "http://example.test/")
    monkeypatch.setenv("QED_TRACKER_PORT", "8901")
    monkeypatch.setenv("QED_DB_HOST", "db.local")
    monkeypatch.setenv("QED_DB_PORT", "3307")
    monkeypatch.setenv("QED_DB_NAME", "qed")
    monkeypatch.setenv("QED_DB_USER", "reader")
    monkeypatch.setenv("QED_DB_PASSWORD", "secret")
    monkeypatch.chdir(tmp_path)

    settings = load_settings()

    assert settings.llm_model == "qwen-test"
    assert settings.axiom_url == "http://example.test"
    assert settings.port == 8901
    assert settings.db_host == "db.local"
    assert settings.db_port == 3307
    assert settings.db_name == "qed"
    assert settings.db_user == "reader"
    assert settings.db_password == "secret"
    assert settings.db_configured


def test_load_settings_maps_llm_timeout(monkeypatch, tmp_path):
    """REQ-061 同步：QED_LLM_TIMEOUT→llm_timeout_seconds（根仓库同键名约定）。

    原默认 60s 硬顶曾致 courses@v3 长生成（47~72s）ReadTimeout；可配置后按根 .env 治理。
    """
    monkeypatch.setenv("QED_LLM_TIMEOUT", "300")
    monkeypatch.chdir(tmp_path)

    settings = load_settings()

    assert settings.llm_timeout_seconds == 300.0


def test_load_settings_defaults_without_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    settings = load_settings()

    assert settings.data_root == (tmp_path / "dataset").resolve()
    assert settings.axiom_url == "http://127.0.0.1:8902"
    assert settings.port == 8901
    assert settings.db_name == "qed"
    assert settings.db_password == ""
    assert not settings.db_configured
    assert settings.llm_timeout_seconds == 300.0  # REQ-061 同步：默认 300s（原 60s 硬顶）


def test_load_settings_book_keys_defaults(monkeypatch, tmp_path):
    """QED-050：QED_BOOK_* 八键内置默认值（download-pipeline.md 配置表）。"""
    monkeypatch.chdir(tmp_path)
    settings = load_settings()
    assert settings.book_candidate_budget == 300.0
    assert settings.book_min_pages == 10
    assert settings.book_min_size_bytes == 204800
    assert settings.book_search_limit == 8
    assert settings.book_query_variants == 3
    assert settings.book_llm_query
    assert settings.book_llm_confirm
    assert settings.book_llm_budget == 8


def test_load_settings_maps_book_keys(monkeypatch, tmp_path):
    """QED-050：QED_BOOK_* 八键环境映射（候选预算/验收门槛/检索限额/LLM 开关与预算）。"""
    monkeypatch.setenv("QED_BOOK_CANDIDATE_BUDGET", "120")
    monkeypatch.setenv("QED_BOOK_MIN_PAGES", "5")
    monkeypatch.setenv("QED_BOOK_MIN_SIZE_BYTES", "1024")
    monkeypatch.setenv("QED_BOOK_SEARCH_LIMIT", "4")
    monkeypatch.setenv("QED_BOOK_QUERY_VARIANTS", "2")
    monkeypatch.setenv("QED_BOOK_LLM_QUERY", "false")
    monkeypatch.setenv("QED_BOOK_LLM_CONFIRM", "false")
    monkeypatch.setenv("QED_BOOK_LLM_BUDGET", "3")
    monkeypatch.chdir(tmp_path)

    settings = load_settings()

    assert settings.book_candidate_budget == 120.0
    assert settings.book_min_pages == 5
    assert settings.book_min_size_bytes == 1024
    assert settings.book_search_limit == 4
    assert settings.book_query_variants == 2
    assert not settings.book_llm_query
    assert not settings.book_llm_confirm
    assert settings.book_llm_budget == 3


def test_fetch_attempt_timeout_alias_feeds_book_budget(monkeypatch, tmp_path):
    """QED_BOOK_CANDIDATE_BUDGET 取代 QED_FETCH_ATTEMPT_TIMEOUT：旧键一版别名仍生效，新键优先。"""
    monkeypatch.delenv("QED_BOOK_CANDIDATE_BUDGET", raising=False)
    monkeypatch.setenv("QED_FETCH_ATTEMPT_TIMEOUT", "450")
    monkeypatch.chdir(tmp_path)
    assert load_settings().book_candidate_budget == 450.0
    monkeypatch.setenv("QED_BOOK_CANDIDATE_BUDGET", "300")
    assert load_settings().book_candidate_budget == 300.0  # 新键覆盖旧别名


def test_load_settings_maps_qed_data_root(monkeypatch, tmp_path):
    """ARCH-019 统一数据根：QED_DATA_ROOT→data_root 映射，三项目共享同一目录树。"""

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QED_DATA_ROOT", str(tmp_path / "shared-dataset"))
    settings = load_settings()
    assert settings.data_root == (tmp_path / "shared-dataset").resolve()


def test_llm_key_reads_api_key_without_entering_settings(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # 隔离真实 .env：密钥只经环境读取
    monkeypatch.setenv("API_KEY", "api-secret")
    assert llm_api_key() == "api-secret"
    assert "api-secret" not in repr(load_settings())


def test_llm_api_key_reads_only_api_key(monkeypatch, tmp_path):
    """QED-038（ARCH-017）：逐厂商 key 别名全部取消，llm_api_key 只读唯一密钥 API_KEY。"""
    monkeypatch.chdir(tmp_path)  # 隔离真实 .env，纯环境变量行为
    monkeypatch.setenv("API_KEY", "primary")
    monkeypatch.setenv("DASHSCOPE_API_KEY", "legacy")
    monkeypatch.setenv("QWEN_API_KEY", "retired")
    assert llm_api_key() == "primary"
    monkeypatch.delenv("API_KEY")
    assert llm_api_key() == ""  # DASHSCOPE_API_KEY / QWEN_API_KEY 不再回退
    monkeypatch.delenv("DASHSCOPE_API_KEY")
    monkeypatch.delenv("QWEN_API_KEY")
    assert llm_api_key() == ""


def test_load_settings_reads_own_env_file_first(monkeypatch, tmp_path):
    """自身 .env 生效：QED_* 与 API_KEY 从仓库根 .env 读取（QED-037 ①）。"""
    for name in ("QED_MODEL", "QED_DB_PASSWORD", "QED_API_SELECT", "QED_LLM_GATEWAY_URL"):
        monkeypatch.delenv(name, raising=False)
    (tmp_path / ".env").write_text(
        "QED_MODEL=qwen-own\nQED_DB_PASSWORD=own-secret\nQED_API_SELECT=local\n"
        "QED_LLM_GATEWAY_URL=http://127.0.0.1:8900\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    settings = load_settings()
    assert settings.llm_model == "qwen-own"
    assert settings.db_password == "own-secret"
    assert settings.db_configured
    assert settings.api_select == "local"
    assert settings.llm_gateway_url == "http://127.0.0.1:8900"


def test_root_env_fallback_when_own_env_missing(monkeypatch, tmp_path):
    """自身 .env 缺失时向上走查根 .env 兜底。"""
    monkeypatch.delenv("QED_MODEL", raising=False)
    (tmp_path / ".env").write_text("QED_MODEL=root-model\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    monkeypatch.chdir(sub)
    settings = load_settings()
    assert settings.llm_model == "root-model"


def test_real_environment_overrides_env_file(monkeypatch, tmp_path):
    """真实环境变量优先级高于 .env 文件。"""
    (tmp_path / ".env").write_text("QED_MODEL=file-model\n", encoding="utf-8")
    monkeypatch.setenv("QED_MODEL", "env-model")
    monkeypatch.chdir(tmp_path)
    assert load_settings().llm_model == "env-model"


def test_empty_env_value_lets_fallback_apply(monkeypatch, tmp_path):
    """自身 .env 空值（如 QED_DB_PASSWORD=）不覆盖，兜底来源（根 .env）仍可生效。"""
    monkeypatch.delenv("QED_DB_PASSWORD", raising=False)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / ".env").write_text("QED_DB_PASSWORD=\n", encoding="utf-8")
    (tmp_path / ".env").write_text("QED_DB_PASSWORD=root-secret\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path / "sub")
    assert load_settings().db_password == "root-secret"


def test_api_select_and_gateway_url_from_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("QED_API_SELECT", "qed-engine")
    monkeypatch.setenv("QED_LLM_GATEWAY_URL", "http://gw.example:8900")
    settings = load_settings()
    assert settings.api_select == "qed-engine"
    assert settings.llm_gateway_url == "http://gw.example:8900"


def test_math_catalog_is_frozen_and_has_unique_targets():
    assert list_catalogs() == ("math-qe",)
    catalog = load_catalog("math-qe")
    assert catalog.status == "frozen"
    assert len(catalog.targets) == 54
    assert len({target.id for target in catalog.targets}) == 54
    assert {target.course_id for target in catalog.targets} == {
        "math_analysis", "linear_algebra", "topology", "real_analysis",
        "complex_analysis", "functional_analysis", "ordinary_differential_equations",
        "partial_differential_equations", "abstract_algebra", "qe_prep", "probability",
        "stochastic_processes", "high_dimensional_probability",
    }


def test_catalog_targets_have_set_no_field():
    """QED-024：CatalogTarget 含 set_no 可选字段，取值受限（空/1~4/en）。"""
    catalog = load_catalog("math-qe")
    assert catalog.targets
    for target in catalog.targets:
        assert isinstance(target.set_no, str)
        assert target.set_no in ("", "1", "2", "3", "4", "en")


def test_math_analysis_set_no_matches_note():
    """QED-024：01 数学分析套归属与既有 note 一致——套一 Rudin 中译/吉米多维奇/费定晖、
    套二 菲赫金哥尔茨 3 卷 + 谢惠民 2 册、套三 陈纪修 上/下/答案、英文对照 Rudin 英文原版 + Pólya。"""
    catalog = load_catalog("math-qe")
    targets = {target.id: target for target in catalog.targets}
    set1 = {"01-rudin-zh", "01-demidovich", "01-feidinghui"}
    set2 = {"01-fikhtengolts-v1", "01-fikhtengolts-v2", "01-fikhtengolts-v3",
            "01-xiehuimin-v1", "01-xiehuimin-v2"}
    set3 = {"01-chenjixiu-v1", "01-chenjixiu-v2", "01-chenjixiu-answers"}
    en = {"01-rudin-en", "01-polya"}
    for target_id in set1:
        assert targets[target_id].set_no == "1", target_id
    for target_id in set2:
        assert targets[target_id].set_no == "2", target_id
    for target_id in set3:
        assert targets[target_id].set_no == "3", target_id
    for target_id in en:
        assert targets[target_id].set_no == "en", target_id


def test_math_catalog_includes_chenjixiu_volumes():
    """2026-08-07 定稿拆分：01 套三陈纪修《数学分析》按上/下册 + 习题答案三个目标，
    同一 archive 条目（math_analysis_chenjixiu）内以 file_hint 分别选文件（同源去重例外）。
    title 保持条目级「数学分析」不带卷号，否则与 archive 条目标题 strict 匹配失败。"""
    catalog = load_catalog("math-qe")
    targets = {target.id: target for target in catalog.targets}
    v1 = targets["01-chenjixiu-v1"]
    v2 = targets["01-chenjixiu-v2"]
    answers = targets["01-chenjixiu-answers"]
    assert v1.course_id == "math_analysis" and v1.kind == "book" and v1.file_hint == "第三版 上"
    assert v2.course_id == "math_analysis" and v2.kind == "book" and v2.file_hint == "第三版 下"
    assert answers.kind == ResourceKind.EXERCISE and answers.file_hint == "习题答案"
    assert all(target.title == "数学分析" and target.language == "zh" and "陈纪修" in target.authors for target in (v1, v2, answers))


def test_supplement_and_solutions_roles_are_retired():
    """QED-034：solutions 角色与 supplement kind 全量退休（solutions≈exercises 冗余）；
    catalog 不再产生 supplement kind 或 solutions 角色。"""
    from qed_tracker.models import BookRole, ResourceKind

    assert not hasattr(ResourceKind, "SUPPLEMENT")
    assert not hasattr(BookRole, "SOLUTIONS")
    catalog = load_catalog("math-qe")
    assert all(target.kind is not None for target in catalog.targets)
    assert all("solutions" not in target.roles for target in catalog.targets)
    assert all("supplement" not in target.roles for target in catalog.targets)


def test_target_roles_follow_kind_and_allow_multi_role():
    """方案 A（2026-08-12）+ QED-034：catalog target roles 多值——一套书可同时是教材与习题集。
    未显式指定时按 kind 推导（book→[textbook]、exercise→[exercises]）。"""
    from qed_tracker.models import BookRole

    catalog = load_catalog("math-qe")
    targets = {target.id: target for target in catalog.targets}
    # 谢惠民《习题课讲义》：QED-034 裁决仅 exercises（非 textbook+exercises）
    assert targets["01-xiehuimin-v1"].roles == (BookRole.EXERCISES,)
    assert targets["01-xiehuimin-v2"].roles == (BookRole.EXERCISES,)
    # 普通 book 按 kind 推导
    assert targets["01-rudin-zh"].roles == (BookRole.TEXTBOOK,)
    assert targets["01-demidovich"].roles == (BookRole.EXERCISES,)
    # 费定晖题解与陈纪修答案册：kind=exercise、roles=[exercises]（QED-034）
    assert targets["01-feidinghui"].roles == (BookRole.EXERCISES,)
    assert targets["01-chenjixiu-answers"].roles == (BookRole.EXERCISES,)
    assert BookRole.TEXTBOOK.value == "textbook"


def test_resource_record_roles_roundtrip():
    """方案 A：ResourceRecord.roles 从 catalog target 继承（可选字段，schema v1 向后兼容）。"""
    from qed_tracker.models import ResourceRecord

    record = ResourceRecord(
        resource_id="sha256:abc",
        kind="book",
        title="数学分析",
        authors=["陈纪修"],
        language="zh",
        year="",
        identifiers={},
        source={},
        file={"relative_path": "raw/x.pdf", "sha256": "abc", "size_bytes": 1, "mime_type": "application/pdf", "page_count": 1},
        roles=["textbook"],
    )
    payload = record.to_dict()
    assert payload["roles"] == ["textbook"]
    restored = ResourceRecord.from_dict(payload)
    assert restored.roles == ["textbook"]
    # 无 roles 时向后兼容（旧 JSON 无该字段）
    del payload["roles"]
    legacy = ResourceRecord.from_dict(payload)
    assert legacy.roles is None


def test_candidate_links_serialize_for_json_api():
    """QED-021：Candidate.links 携带人工下载方案（libgen 等 metadata_only 来源），
    asdict 后必须 JSON 可序列化（FastAPI 响应与 source 落库）。"""
    import json
    from dataclasses import asdict

    from qed_tracker.models import Availability

    candidate = Candidate(
        "libgen_li", "138660986", "微积分学教程 第一卷", ("菲赫金哥尔茨",), "zh",
        availability=Availability.METADATA_ONLY,
        links=(
            DownloadLink("Torrent", "magnet:?xt=urn:btih:abc", "torrent"),
            DownloadLink("IPFS", "https://cloudflare-ipfs.com/ipfs/QmX", "ipfs"),
        ),
    )
    value = asdict(candidate)
    assert value["links"][0] == {"label": "Torrent", "url": "magnet:?xt=urn:btih:abc", "kind": "torrent"}
    json.dumps(value)  # JSON 可序列化


def test_strict_match_requires_title_author_language_and_edition():
    target = next(target for target in load_catalog("math-qe").targets if target.id == "03-munkres")
    exact = Candidate("source", "1", "Topology, Second Edition", ("James Munkres",), "English", edition="2nd")
    missing_language = Candidate("source", "2", "Topology, Second Edition", ("James Munkres",), "", edition="2nd")
    wrong_author = Candidate("source", "3", "Topology, Second Edition", ("Other",), "English", edition="2nd")

    assert match_candidate(exact, target).strict
    assert not match_candidate(missing_language, target).strict
    assert not match_candidate(wrong_author, target).strict


def test_strict_match_accepts_metadata_only_source():
    """QED-021：libgen 等 metadata_only 来源（无直链，人工下载方案）元数据严格匹配
    时同样判定 strict——evaluate 收录候选（带 links），人工 confirm 后按方案下载再登记；
    若 metadata_only 永远不 strict，候选与 links 永远无法展示（只落 pending_manual）。"""
    from qed_tracker.models import Availability

    target = next(target for target in load_catalog("math-qe").targets if target.id == "03-munkres")
    exact = Candidate("libgen_li", "1", "Topology, Second Edition", ("James Munkres",), "English", edition="2nd", availability=Availability.METADATA_ONLY)
    assert match_candidate(exact, target).strict


def test_load_settings_strips_inline_comment_in_env_value(monkeypatch, tmp_path):
    """.env 值支持剥离内联注释（` #`）：`QED_DB_NAME=qed_test        # qed` → "qed_test"。

    QED-053/ADR 0006 排障：根 .env 带 `QED_DB_NAME=qed_test        # qed` 时，
    解析若不剥离会导致库名含注释、errno 1049 Unknown database；`#` 前无空格不剥离。
    """
    monkeypatch.delenv("QED_DB_NAME", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("QED_DB_NAME=qed_test        # qed\n", encoding="utf-8")
    assert load_settings().db_name == "qed_test"


def test_load_settings_keeps_hash_without_preceding_space(monkeypatch, tmp_path):
    """值内 `#` 前无空格不当作注释：库名 `qed#x`、密码 `secret#pass` 原样保留。"""
    monkeypatch.delenv("QED_DB_NAME", raising=False)
    monkeypatch.delenv("QED_DB_PASSWORD", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "QED_DB_NAME=qed#x\nQED_DB_PASSWORD=secret#pass\n", encoding="utf-8"
    )
    settings = load_settings()
    assert settings.db_name == "qed#x"
    assert settings.db_password == "secret#pass"


def test_load_settings_maps_max_download_bytes(monkeypatch, tmp_path):
    """QED-068 C 步（C-2）：字节硬顶键 QED_MAX_DOWNLOAD_BYTES 可覆盖，默认高于现库最大成品。"""
    monkeypatch.setenv("QED_MAX_DOWNLOAD_BYTES", "4096")
    settings = load_settings()
    assert settings.max_download_bytes == 4096
    monkeypatch.delenv("QED_MAX_DOWNLOAD_BYTES")
    assert load_settings().max_download_bytes >= 512 * 1024 * 1024


def test_default_sources_exclude_google_books(monkeypatch, tmp_path):
    """2026-10-20 QED-079 用户裁决：Google Books 匿名配额是全球共享 consumer 的 Queries per day，
    W-1 实测 22/22 格 429 ⇒ 按「删项即禁用」从默认渠道摘除。适配器与 `PROVIDER_TYPES` 保留，
    显式 `--source google_books` 仍可复测。
    """
    monkeypatch.delenv("QED_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)

    assert DEFAULT_SOURCES == ("internet_archive", "open_library", "libgen_li")
    assert load_settings().sources == DEFAULT_SOURCES
    assert "google_books" in PROVIDER_TYPES
