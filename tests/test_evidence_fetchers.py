"""QED-073 W-10 取证件契约：allowlist、选段规则、缺失入账、缓存复放。

默认测试不得访问公网：所有页面都由 ``httpx.MockTransport`` 提供，
真实连通性由人工试跑（``tmp/q90_evidence_probe.py`` / ``tmp/q90_evidence_run.py``）。
"""

from __future__ import annotations

import ssl
import sys
from pathlib import Path
from urllib.parse import unquote

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from qed_tracker.orchestration import fetchers  # noqa: E402
from qed_tracker.orchestration.evidence import EvidencePacker, excerpt_limit  # noqa: E402
from qed_tracker.orchestration.fetchers import (  # noqa: E402
    FetchError,
    SourceSpec,
    build_client,
    cache_dir_for,
    collect_evidence,
    detect_language,
    fetch_markup,
    select_excerpt,
    source_specs,
    strip_html,
)

_MATH_PAGE = """
<html><head><title>专业介绍</title><style>.x{color:red}</style>
<script>var tip = "本站不再支持您的浏览器";</script></head>
<body><nav><a href="/">首页</a><a href="/jyjx.htm">教育培养</a></nav>
<h2>教育培养</h2>
<p>本系本科生教育强调基础理论与应用能力并重，核心课程包括数学分析、高等代数与解析几何、概率论与数理统计，
并按方向开设复分析、实变函数、微分方程等进阶课程，使学生具备继续攻读研究生学位所需的完整基础。</p>
<p>学制四年，授予理学学士学位。毕业学分要求为 150 学分，其中专业课与实践环节按培养方案分模块组织，
学生可在第三学期起按方向选修，并在第四学年完成毕业论文。</p>
<h2>研究生教学</h2>
<p>研究生阶段按基础数学、应用数学、概率统计与计算数学四个方向组织培养，此段属于下一节不应被取用。</p>
</body></html>
"""

_COURSE_LIST_PAGE = """
<html><body><h1>Mathematics (Course 18)</h1>
<h2>General Mathematics</h2>
<h3>18.01 Calculus</h3>
<p>Differentiation and integration of functions of one variable, with applications to physical and social
science problems. Informal treatment of limits and continuum.</p>
<h3>18.02 Multivariable Calculus</h3>
<p>Calculus of functions of several variables with applications to vector theory, including linear
transformations, multiple integrals, and vector calculus in two and three dimensions.</p>
<h2>Analysis</h2>
<p>Real analysis subjects are catalogued under their own heading and must not leak into the listing above.</p>
</body></html>
"""

_PROGRAM_PAGE = """
<html><body><h1>Curriculum</h1>
<h2>Curriculum Overview</h2>
<p>The department requires a first-year programming sequence, a mathematics core covering calculus and linear
algebra, and advanced subjects in algorithms, systems and artificial intelligence, so that every graduate can
reason about both software and the hardware underneath it.</p>
<h2>Advising</h2>
<p>Advising notes belong to another section and must not be merged into the curriculum excerpt above.</p>
</body></html>
"""

_NAV_ONLY_PAGE = """
<html><body><nav><a href="/">首页</a></nav>
<div class="list"><a href="/info/1.htm">关于举办2026年暑期学校的通知</a>
<a href="/info/2.htm">计算机系本科生开学典礼举行</a>
<a href="/info/3.htm">教务教学委员会会议纪要</a></div>
<footer>版权所有 Copyright</footer></body></html>
"""


def _client(pages: dict[str, str]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        # httpx 会把中文路径百分号编码，用例按原样书写键名，这里先还原再查表。
        body = pages.get(unquote(str(request.url)))
        if body is None:
            raise httpx.ConnectTimeout("simulated unreachable host", request=request)
        return httpx.Response(
            200, text=body, request=request, headers={"Content-Type": "text/html; charset=utf-8"}
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def _spec(**overrides: object) -> SourceSpec:
    base = {
        "source_id": "probe-01",
        "family": "Tsinghua",
        "institution": "Tsinghua",
        "title": "专业介绍",
        "url": "https://www.math.tsinghua.edu.cn/jyjx/bksjx/zyjs.htm",
        "section_keywords": ("教育培养", "专业介绍"),
    }
    base.update(overrides)
    return SourceSpec(**base)  # type: ignore[arg-type]


def test_allowlist_rejects_hosts_outside_the_authoritative_sources() -> None:
    never_called = httpx.Client(
        transport=httpx.MockTransport(lambda request: pytest.fail("白名单外主机不得发起请求"))
    )
    with pytest.raises(FetchError, match="白名单"):
        fetch_markup(never_called, "https://zh.wikipedia.org.evil.example/summary")
    with pytest.raises(FetchError, match="https"):
        fetch_markup(never_called, "http://math.mit.edu/academics/undergrad")
    never_called.close()


def test_client_goes_direct_and_keeps_tls_verification_on() -> None:
    client = build_client()
    try:
        assert client.trust_env is False
        assert client._transport._pool._ssl_context.verify_mode is ssl.CERT_REQUIRED
    finally:
        client.close()
    relaxed = build_client(tls_verify=False)
    try:
        assert relaxed._transport._pool._ssl_context.verify_mode is not ssl.CERT_REQUIRED
    finally:
        relaxed.close()


def test_client_routes_public_hosts_only_through_explicit_proxy() -> None:
    """无显式代理＝直连；给了代理＝白名单公网目标改道，且仍然不跟随环境（Q84-m 甲）。"""
    url = httpx.URL("https://en.wikipedia.org/api/rest_v1/page/summary/Linear_algebra")
    direct = build_client()
    try:
        assert direct._transport_for_url(url) is direct._transport
    finally:
        direct.close()
    proxied = build_client(proxy="http://127.0.0.1:7890")
    try:
        assert proxied.trust_env is False
        assert proxied._transport_for_url(url) is not proxied._transport
        assert proxied._transport._pool._ssl_context.verify_mode is ssl.CERT_REQUIRED
    finally:
        proxied.close()


def test_allowlist_keeps_loopback_service_hosts_out_of_any_route() -> None:
    """P-1 的「回环一律绕开」由白名单结构性保证：8900/8901 从来不是可取源目标。"""
    never_called = build_client(proxy="http://127.0.0.1:7890")
    try:
        for url in ("https://127.0.0.1:8900/v1/chat", "https://localhost:8901/health"):
            with pytest.raises(FetchError, match="白名单"):
                fetch_markup(never_called, url)
    finally:
        never_called.close()


def test_collect_evidence_passes_proxy_to_built_client(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_build_client(**kwargs: object) -> httpx.Client:
        seen.update(kwargs)
        return httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(404)))

    monkeypatch.setattr(fetchers, "build_client", fake_build_client)
    collect_evidence("高等数学", proxy="http://127.0.0.1:7890", now="2026-10-31T00:00:00Z")
    assert seen["proxy"] == "http://127.0.0.1:7890"


def test_excerpt_takes_the_named_section_and_stops_at_the_next_sibling_heading() -> None:
    spec = _spec(url="https://www.eecs.mit.edu/x", section_keywords=("Curriculum Overview",))
    excerpt, locator, matched = select_excerpt(_PROGRAM_PAGE, spec, 2600)
    assert matched is True
    assert locator.startswith("节「Curriculum Overview」")
    assert "reason about both software" in excerpt
    assert "Advising notes" not in excerpt


def test_nested_headings_stay_inside_the_section_they_belong_to() -> None:
    """MIT 课程目录式页面：h3 课程名是 h2 节的**内容**，不是换节信号。

    曾按「任何标题都换节」实现，结果 catalog 18/6 两页的本节正文被 h3 立刻截空，
    选段退回页面导语，取到的却是兄弟会名单（实测 tmp/_q90_evidence_report.txt）。
    """
    spec = _spec(url="https://catalog.mit.edu/subjects/18/", section_keywords=("General Mathematics",))
    excerpt, locator, matched = select_excerpt(_COURSE_LIST_PAGE, spec, 2600)
    assert matched is True
    assert locator.startswith("节「General Mathematics」")
    assert "18.01 Calculus" in excerpt and "18.02 Multivariable Calculus" in excerpt
    assert "must not leak into the listing" not in excerpt


def test_excerpt_skips_navigation_and_browses_only_the_body_of_a_section() -> None:
    excerpt, locator, matched = select_excerpt(_MATH_PAGE, _spec(), 2600)
    assert matched is True
    assert "教育培养" in locator
    assert "首页" not in excerpt and "不再支持您的浏览器" not in excerpt
    assert "研究生阶段按基础数学" not in excerpt
    assert "数学分析、高等代数" in excerpt


def test_packing_into_the_quota_never_leaves_the_excerpt_unbounded() -> None:
    excerpt, _, _ = select_excerpt(_MATH_PAGE, _spec(), 300)
    assert 0 < len(excerpt) <= 300
    assert excerpt.endswith("。")

    # 配额小到连一句完整话都装不下时，宁可判该源不可用，也不腰斩句子凑一段假正文。
    with pytest.raises(FetchError, match="无可用正文"):
        select_excerpt(_MATH_PAGE, _spec(), 120)


def test_a_long_paragraph_is_clipped_at_a_sentence_boundary_not_dropped() -> None:
    markup = "<html><body><h2>专业介绍</h2><p>" + "数学分析训练连续量。" * 100 + "</p></body></html>"
    excerpt, _, _ = select_excerpt(markup, _spec(), 850)
    assert 0 < len(excerpt) <= 850
    assert excerpt.endswith("。")


def test_pages_whose_body_is_only_navigation_are_refused_not_packed() -> None:
    with pytest.raises(FetchError, match="无可用正文"):
        select_excerpt(_NAV_ONLY_PAGE, _spec(), 2600)
    stripped = strip_html(_MATH_PAGE)
    assert "本站不再支持您的浏览器" not in stripped
    assert "color:red" not in stripped


def test_detect_language_moves_the_excerpt_quota_with_the_script() -> None:
    assert detect_language("数学分析是研究函数极限微分积分的学科，共约六十字左右。" * 12) == "zh"
    assert detect_language("Calculus is the mathematical study of continuous change." * 12) == "en"
    assert excerpt_limit("zh") < excerpt_limit("en")


def test_collect_records_an_unreachable_family_instead_of_substituting_it(monkeypatch: pytest.MonkeyPatch) -> None:
    wiki = "https://zh.wikipedia.org/api/rest_v1/page/summary/数学分析"
    specs = (
        _spec(source_id="wiki-01", family="wikipedia", institution="Wikipedia", url=wiki, parser="wiki_summary"),
        _spec(source_id="tsinghua-01"),
    )
    monkeypatch.setitem(fetchers.SOURCE_SPECS, "高等数学", specs)
    # 维基族不进 mock 表＝模拟通路不可达：它必须如实记入 coverage，而不是由别的信源顶替。
    client = _client({"https://www.math.tsinghua.edu.cn/jyjx/bksjx/zyjs.htm": _MATH_PAGE})
    result = collect_evidence("数学（高等数学）", client=client, now="2026-10-27T00:00:00Z")
    client.close()

    assert [row["ok"] for row in result.coverage] == [False, True]
    assert "ConnectTimeout" in result.coverage[0]["reason"]
    assert [source.source_id for source in result.sources] == ["tsinghua-01"]

    packed = EvidencePacker().pack(
        domain_name="数学（高等数学）",
        scope_hint="",
        language="zh",
        phase="domain",
        sources=result.sources,
        requested_families=result.requested_families,
    )
    assert packed.bundle["coverage"]["missing"] == [{"family": "wikipedia", "reason": "not_collected"}]
    assert packed.bundle["coverage"]["collected_families"] == ["Tsinghua"]


def test_wiki_summary_parser_reads_the_lead_without_html_noise(monkeypatch: pytest.MonkeyPatch) -> None:
    wiki = "https://zh.wikipedia.org/api/rest_v1/page/summary/数学分析"
    payload = '{"title": "数学分析", "extract": "数学分析是微积分学的基础部分，主要研究极限、导数与积分。"}'
    specs = (_spec(source_id="wiki-01", family="wikipedia", institution="Wikipedia", url=wiki, parser="wiki_summary"),)
    monkeypatch.setitem(fetchers.SOURCE_SPECS, "高等数学", specs)
    client = _client({wiki: payload})
    result = collect_evidence("高等数学", client=client, now="2026-10-27T00:00:00Z")
    client.close()

    source = result.sources[0]
    assert source.language == "zh"
    assert source.locator == "维基摘要首段「数学分析」"
    assert result.coverage[0]["section_matched"] is True


def test_cache_dir_replays_pages_without_touching_the_network(tmp_path: Path) -> None:
    cache = cache_dir_for(tmp_path, "数学（高等数学）")
    assert cache.parts[-4:] == ("tmp", "qed-tracker", "evidence", "数学-高等数学")
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, text=_MATH_PAGE, request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    url = "https://www.math.tsinghua.edu.cn/jyjx/bksjx/zyjs.htm"
    first, from_cache = fetch_markup(client, url, cache_dir=cache)
    second, from_cache_again = fetch_markup(client, url, cache_dir=cache)
    client.close()

    assert from_cache is False and from_cache_again is True
    assert calls == [url]
    assert first == second


def test_only_registered_domains_get_a_retrieval_plan() -> None:
    assert source_specs("数学（高等数学）"), "别名归一后必须命中先验规范名的检索表"
    assert len(source_specs("计算机科学与技术")) == 4
    assert source_specs("计算机") == ()
    families = {spec.family for name in ("高等数学", "计算机科学与技术") for spec in fetchers.SOURCE_SPECS[name]}
    assert families == {"wikipedia", "MIT", "Tsinghua"}
    for name in ("高等数学", "计算机科学与技术"):
        ids = [spec.source_id for spec in fetchers.SOURCE_SPECS[name]]
        assert len(ids) == len(set(ids))
        for spec in fetchers.SOURCE_SPECS[name]:
            fetchers.require_allowed_url(spec.url)


_SECTIONED_CATALOG = """
<html><body><h1>Mathematics (Course 18)</h1>
<h2>General Mathematics</h2>
<h3>18.01 Calculus</h3><p>One-variable calculus with applications to physical systems and graphs.</p>
<h3>18.02 Calculus</h3><p>Calculus of several variables, vector fields and multiple integrals.</p>
<h3>18.03 Differential Equations</h3><p>Modeling of physical systems and solutions of first-order ODEs.</p>
<h2>Analysis</h2>
<h4>18.100 Real Analysis</h4><p>Rigorous treatment of limits, continuity and measure on the real line.</p>
<h4>18.101 Analysis II</h4><p>Continuation of the rigorous analysis sequence with metric spaces.</p>
<h2>Topology and Geometry</h2>
<h4>18.901 Introduction to Topology</h4><p>Point-set topology, compactness, connectedness and continuity.</p>
</body></html>
"""


def _index_spec(**overrides: object) -> SourceSpec:
    base = {
        "source_id": "catalog-index",
        "family": "MIT",
        "institution": "MIT",
        "title": "MIT Course 18 - Course Index",
        "url": "https://catalog.mit.edu/subjects/18/",
        "index_per_section": 2,
    }
    base.update(overrides)
    return SourceSpec(**base)  # type: ignore[arg-type]


def test_course_index_covers_every_section_and_stops_at_the_budget() -> None:
    """段2 证据形态：单节摘录只覆盖第一块，索引必须铺到每一节（含末尾的拓扑）。"""
    excerpt, locator, matched = select_excerpt(_SECTIONED_CATALOG, _index_spec(), 2600)
    assert matched is True
    assert locator.startswith("课程索引")
    assert "【General Mathematics】" in excerpt
    assert "【Analysis】" in excerpt and "18.100 Real Analysis" in excerpt
    assert "【Topology and Geometry】" in excerpt and "18.901 Introduction to Topology" in excerpt
    assert "18.03 Differential Equations" not in excerpt, "每节至多取 per_section 门"

    # 预算收紧时按节轮转切齐：每节至少留一条，第二轮之后不再收
    first_round, _, _ = select_excerpt(_SECTIONED_CATALOG, _index_spec(index_per_section=1), 2600)
    trimmed, _, _ = select_excerpt(_SECTIONED_CATALOG, _index_spec(), len(first_round) + 5)
    assert trimmed == first_round
    assert trimmed.count("【") == 3


def test_course_index_wins_over_section_keywords_when_configured() -> None:
    spec = _index_spec(section_keywords=("Analysis",))
    excerpt, locator, matched = select_excerpt(_SECTIONED_CATALOG, spec, 2600)
    assert matched is True
    assert locator.startswith("课程索引")
    assert "【General Mathematics】" in excerpt


_VARIANT_CATALOG = """
<html><body><h1>Mathematics (Course 18)</h1>
<h2>Analysis</h2>
<h4>18.100A Real Analysis</h4><p>Rigorous treatment of limits, continuity and measure on the real line.</p>
<h4>18.100B Real Analysis</h4><p>Continuation of real analysis with metric spaces and uniform convergence.</p>
<h4>18.100P Real Analysis</h4><p>Practical version of the real analysis sequence with computation.</p>
<h4>18.102 Introduction to Functional Analysis</h4><p>Hilbert and Banach spaces, bounded operators and spectral theory.</p>
<h4>18.1021 Introduction to Functional Analysis</h4><p>Variant registration of the functional analysis subject with recitation.</p>
<h4>18.103 Fourier Analysis</h4><p>Fourier series, Fourier transform and applications to partial differential equations.</p>
<h4>18.104 Seminar in Analysis</h4><p>Topics in analysis chosen from current research literature and classical problems.</p>
<h4>18.112 Functions of a Complex Variable</h4><p>Complex analysis: analytic functions, contour integration and residues.</p>
</body></html>
"""


def test_course_index_keeps_one_entry_per_distinct_course_base() -> None:
    """同基课号变体（18.100A/B/P）只留首条：否则一节名额被变体吃光，真课程进不来。"""
    excerpt, _, _ = select_excerpt(_VARIANT_CATALOG, _index_spec(index_per_section=4), 2600)
    assert "18.100A Real Analysis" in excerpt
    assert "18.100B Real Analysis" not in excerpt and "18.100P Real Analysis" not in excerpt
    assert "18.102 Introduction to Functional Analysis" in excerpt
    assert "18.1021 Introduction to Functional Analysis" not in excerpt, "同族同名变体不重复占名额"
    assert "18.103 Fourier Analysis" in excerpt, "腾出的名额应给排在后面的专题"
    assert "18.112 Functions of a Complex Variable" not in excerpt, "去重后仍按 per_section 截断"


def test_course_index_spec_budget_widens_the_index_beyond_the_language_quota() -> None:
    """目录索引按英文 2600 装不下全部节；源自带上限后篇幅放开，且上限随源进打包件。"""
    sections = "".join(
        f"<h2>Section {index}</h2>"
        + "".join(
            f"<h3>18.{index}{slot:02d} Distinct Topic {index}-{slot}</h3><p>Course body text.</p>"
            for slot in range(5)
        )
        for index in range(20)
    )
    page = f"<html><body><h1>Catalog</h1>{sections}</body></html>"
    url = "https://catalog.mit.edu/subjects/18/"
    client = _client({url: page})
    default_source, _ = fetchers.fetch_source(
        client, _index_spec(index_per_section=5), retrieved_at="2026-10-27T00:00:00Z"
    )
    wide_source, _ = fetchers.fetch_source(
        client,
        _index_spec(index_per_section=5, excerpt_chars=5200),
        retrieved_at="2026-10-27T00:00:00Z",
    )
    client.close()

    assert len(default_source.excerpt) <= excerpt_limit("en")
    assert len(wide_source.excerpt) > len(default_source.excerpt)
    assert wide_source.excerpt.count("【") == 20
    assert wide_source.excerpt_budget == 5200


def test_retrieval_plan_splits_domain_and_courses_variants() -> None:
    domain_ids = [spec.source_id for spec in source_specs("数学（高等数学）", "domain")]
    course_ids = [spec.source_id for spec in source_specs("数学（高等数学）", "courses")]
    assert "mit-02" in domain_ids and "mit-02-index" not in domain_ids
    assert "mit-02-index" in course_ids and "mit-02" not in course_ids
    assert {"wiki-01", "mit-01", "tsinghua-01"} <= set(domain_ids) & set(course_ids)
    for spec in source_specs("数学（高等数学）", "courses"):
        assert spec.family in {"wikipedia", "MIT", "Tsinghua"}
