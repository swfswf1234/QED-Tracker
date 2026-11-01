"""只读信源检索件（QED-073 W-10，裁决 R-13/R-16）：链路 v2 的 ① 步，零次模型调用。

它把 allowlist 内的官方页面变成 ``EvidenceSource``，供 ``EvidencePacker`` 收缩后导入生成步。
检索词由本模块的固定表给出——不让模型决定检索词（多一次调用、不可复现，先验表已含锚点课）。

两条机器侧硬约束写在默认值里，不得靠放宽业务参数绕行：

* 路由只认显式 ``proxy``，``trust_env`` 恒为 ``False``。2026-10-27 取证时注册表代理
  （``127.0.0.1:7890``）把全部出境 TLS 打成 ``WinError 10054``、直连反而 200，故当时写死直连
  （取证见 ``docs/plans/2026-09-28-exploration-pipeline-local.md``「2026-10-27 信源可达性取证」）；
  2026-10-31 复测该代理已活、直连反全灭（见 ``docs/plans/2026-10-31-qed084-stage3-tutorials-contract.md``
  前置条件 P-1），故改为「显式代理优先、默认仍直连」，绝不自动跟随环境或注册表——系统代理一旦生效
  会把本机回环（8900/8901）打成假 502，而 ``ALLOWED_HOSTS`` 里没有回环主机，代理打不到服务自身。
* TLS 校验默认开启，只有调用方显式传 ``tls_verify=False`` 才关闭。

页面正文**整段取舍**：命中「学科设置」类节标题即取该节，否则取首段若干段；装不下配额的段落
整段不进摘录，绝不腰斩句子——与 W-9 的打包口径一致。
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from qed_tracker.orchestration.evidence import EvidenceSource, excerpt_limit
from qed_tracker.prompt_lab.priors import resolve_prior_key

_USER_AGENT = "QED-Tracker/0.5 (local curriculum evidence collection; read-only)"

ALLOWED_HOSTS = frozenset(
    {
        "zh.wikipedia.org",
        "math.mit.edu",
        "eecs.mit.edu",
        "www.eecs.mit.edu",
        "catalog.mit.edu",
        "math.tsinghua.edu.cn",
        "www.math.tsinghua.edu.cn",
        "cs.tsinghua.edu.cn",
        "www.cs.tsinghua.edu.cn",
    }
)
"""精确主机名白名单（不做后缀匹配）：R-16 限定权威方为维基百科 / MIT 官网 / 清华。"""

_HEADING_KINDS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
_CONTENT_TAGS = ("p", "dd", "blockquote", "li")
_SKIP_TAGS = frozenset(
    {
        "script",
        "style",
        "noscript",
        "template",
        "svg",
        "form",
        "iframe",
        "head",
        "title",
        "nav",
        "footer",
        "select",
        "button",
    }
)
_BLOCK_BREAKERS = frozenset({"div", "section", "article", "br", "table", "tr", "ul", "ol", "dl"})
_VOID_TAGS = frozenset({"br", "img", "hr", "meta", "link", "input", "source"})

_WS = re.compile(r"[ \t\r\n\f\u00a0\u3000\ufeff\u200b]+")
_NOISE = re.compile(
    r"(版权所有|All\s+Rights\s+Reserved|Cookie|JavaScript|last\s+edited|站内搜索|返回顶部|导航|"
    r"^\[?\d+\]?$|SKIP\s+TO|^\s*(登录|注册|English|中文|首页)\s*$|"
    r"如果您无法在线浏览|Adobe\s+Reader|福昕|人才招聘|首页上页\d*下页|^\s*\d{4}-\d{2}-\d{2}\s)",
    re.IGNORECASE,
)
_MIN_BLOCK_CHARS = 40
_MIN_SECTION_CHARS = 120
"""一节至少要留下这么多正文，否则视命中的是栏目/新闻标题而非「学科设置」正文。"""


class FetchError(RuntimeError):
    """An allowlisted source page could not be read, or yielded no usable body."""


@dataclass(frozen=True)
class SourceSpec:
    source_id: str
    family: str
    institution: str
    title: str
    url: str
    locator: str = ""
    section_keywords: tuple[str, ...] = ()
    parser: str = "page"
    """``page`` = HTML 选段；``wiki_summary`` = 维基 REST 摘要（直接给首段，无导航噪声）。"""
    priority: int = 0
    phase: str = ""
    """``""`` = 两段共用；``domain`` / ``courses`` = 仅该段取用（同一 URL 可有不同取法）。"""
    index_per_section: int = 0
    """>0 时改取「课程索引」：每个 h2 节至多取 N 门课号课名，按节轮转到篇幅上限。"""
    excerpt_chars: int = 0
    """0 = 按语种默认配额；目录索引条目短、一节多门，需比单段正文更大的篇幅才铺得开。"""


@dataclass(frozen=True)
class Block:
    kind: str
    text: str


def _normalize(text: str) -> str:
    return _WS.sub(" ", text).strip()


def _is_cjk(character: str) -> bool:
    code = ord(character)
    return 0x4E00 <= code <= 0x9FFF or 0x3000 <= code <= 0x303F or 0xFF00 <= code <= 0xFFEF


def detect_language(text: str) -> str:
    """按采样段判断语种，决定摘录配额（中文 1 字≈1 token，英文≈4 字符 1 token）。"""
    sample = text[:400]
    if not sample:
        return "zh"
    cjk = sum(1 for character in sample if _is_cjk(character))
    return "zh" if cjk * 2 >= len(sample) else "en"


class _BlockCollector(HTMLParser):
    """把 HTML 拆成标题/正文块；脚本样式与导航区整棵跳过。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self._skip_depth = 0
        self._buffer: list[str] = []
        self._kind: str | None = None

    def _flush(self) -> None:
        kind = self._kind
        self._kind = None
        text = _normalize("".join(self._buffer))
        self._buffer = []
        if kind and text:
            self.blocks.append(Block(kind, text))

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in _VOID_TAGS:
            if tag == "br" and self._kind is not None and not self._skip_depth:
                self._buffer.append(" ")
            return
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in _HEADING_KINDS:
            self._flush()
            self._kind = tag
        elif tag in _CONTENT_TAGS:
            self._flush()
            self._kind = "item" if tag == "li" else "p"
        elif tag in _BLOCK_BREAKERS and self._kind is not None:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag in _HEADING_KINDS or tag in _CONTENT_TAGS or tag in _BLOCK_BREAKERS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._skip_depth or self._kind is None:
            return
        self._buffer.append(data)


def extract_blocks(markup: str) -> list[Block]:
    collector = _BlockCollector()
    collector.feed(markup)
    collector.close()
    collector._flush()
    return collector.blocks


def strip_html(markup: str) -> str:
    """去标签正文（选段失败时的兜底面，也是取证报告「页面可用字符数」的口径）。"""

    class _Stripper(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.parts: list[str] = []
            self._skip_depth = 0

        def handle_starttag(self, tag: str, attrs: Any) -> None:
            if tag in _SKIP_TAGS:
                self._skip_depth += 1
            elif tag in _BLOCK_BREAKERS and tag != "br":
                self.parts.append("\n")

        def handle_endtag(self, tag: str) -> None:
            if tag in _SKIP_TAGS:
                self._skip_depth = max(0, self._skip_depth - 1)

        def handle_data(self, data: str) -> None:
            if not self._skip_depth and data.strip():
                self.parts.append(data)

    stripper = _Stripper()
    stripper.feed(markup)
    lines = [_normalize(part) for part in "".join(stripper.parts).split("\n")]
    return "\n".join(line for line in lines if line and not _NOISE.search(line))


def _is_body(block: Block) -> bool:
    text = block.text
    if len(text) < _MIN_BLOCK_CHARS or "\ufffd" in text:
        return False
    return not _NOISE.search(text)


def _join_whole(blocks: Iterable[Block], max_chars: int) -> str:
    """整段累加到配额为止；一段都装不下时退到句子边界收缩，仍不强行腰斩句中。"""
    picked: list[str] = []
    used = 0
    for block in blocks:
        separator = 1 if picked else 0
        if used + len(block.text) + separator > max_chars:
            if picked:
                break
            clipped = _clip_at_sentence(block.text, max_chars)
            if len(clipped) >= _MIN_BLOCK_CHARS // 2:
                return clipped
            continue
        picked.append(block.text)
        used += len(block.text) + separator
    return "\n".join(picked)


def _clip_at_sentence(text: str, limit: int) -> str:
    """配额与语种不匹配时的兜底收缩：只在有句子边界处切，切不掉则整段舍弃。"""
    if len(text) <= limit:
        return text
    head = text[:limit]
    for separator, keep in (("\n", 0), ("。", 1), (". ", 2)):
        index = head.rfind(separator)
        if index >= limit // 2:
            return head[: index + keep].strip()
    return ""


def _section_of(blocks: list[Block], keywords: tuple[str, ...], max_chars: int) -> tuple[str, str]:
    for index, block in enumerate(blocks):
        level = _HEADING_KINDS.get(block.kind)
        if not level or not any(keyword in block.text for keyword in keywords):
            continue
        following: list[Block] = []
        for candidate in blocks[index + 1 :]:
            child_level = _HEADING_KINDS.get(candidate.kind)
            if child_level and child_level <= level:
                # 同级或更高级标题＝换节；更深层标题（如 MIT 课程目录里的 18.01）仍是本节内容。
                break
            if child_level or _is_body(candidate):
                following.append(candidate)
        text = _join_whole(following, max_chars)
        if len(text) >= _MIN_SECTION_CHARS:
            return text, f"节「{block.text[:24]}」"
    return "", ""


def _lead_of(blocks: list[Block], max_chars: int) -> str:
    parts: list[Block] = []
    for block in blocks:
        if block.kind in _HEADING_KINDS:
            if parts:
                break
            continue
        if _is_body(block):
            parts.append(block)
            if len(_join_whole(parts, max_chars)) >= min(max_chars, 300):
                break
    return _join_whole(parts, max_chars)


_COURSE_ENTRY = re.compile(r"^(\d+\.\d+[A-Z]*)\s+(\S.*)$")
_COURSE_BASE = re.compile(r"^(\d+\.\d+)")


def _same_course_family(left: str, right: str) -> bool:
    """``18.100A``／``18.100``／``18.1011`` 属同族变体；``18.01`` 与 ``18.02`` 不是。"""
    left_base = _COURSE_BASE.match(left)
    right_base = _COURSE_BASE.match(right)
    head = left_base.group(1) if left_base else left
    other = right_base.group(1) if right_base else right
    return head.startswith(other) or other.startswith(head)


def _catalog_index(blocks: list[Block], per_section: int, max_chars: int) -> tuple[str, str]:
    """跨节课程索引：每个 h2 节至多取 ``per_section`` 门「课号 + 课名」，按节轮转到篇幅上限。

    单节正文摘录只覆盖目录的第一块（实测 MIT 18 页只含 18.01~18.022 微积分系列），
    课程生成阶段据此会把课程集压窄；索引铺满全部节，课号还可直接用于 university_basis 溯源。
    轮转定名额后再按节整块输出：末尾的节（拓扑、代数、机器学习等）也能拿到至少一条，
    而模型读到的仍是「节标题 → 该节课名」的连续结构。

    同一节内的「同名同族」重复只留首条：MIT 目录把同一门课登记成 ``18.100A/B/P/Q``、
    ``18.101``／``18.1011`` 这类变体（Analysis 节 27 条里只有 17 条不同），不去重会让变体
    吃掉整节名额、把排在节尾的专题（如 18.103 Fourier Analysis）挤出去；而
    ``18.01 Calculus`` 与 ``18.02 Calculus`` 课号不同族，是两门课，必须都留。
    """
    sections: list[tuple[str, list[str]]] = []
    kept: dict[str, list[tuple[str, str]]] = {}
    slots: dict[str, int] = {}
    current = ""
    for block in blocks:
        if block.kind == "h2":
            current = block.text
            if current not in slots:
                slots[current] = len(sections)
                sections.append((current, []))
                kept[current] = []
        elif current and _HEADING_KINDS.get(block.kind, 0) >= 3 and _COURSE_ENTRY.match(block.text):
            entry = _COURSE_ENTRY.match(block.text)
            titles = sections[slots[current]][1]
            code, title = entry.group(1), entry.group(2).strip()
            if len(titles) < per_section and not any(
                title == other_title and _same_course_family(code, other_code)
                for other_code, other_title in kept[current]
            ):
                titles.append(block.text)
                kept[current].append((code, title))
    take = [0] * len(sections)
    used = 0
    rounds = max((len(titles) for _, titles in sections), default=0)
    for round_no in range(rounds):
        stop = False
        for position, (name, titles) in enumerate(sections):
            if round_no >= len(titles):
                continue
            cost = len(titles[round_no]) + 3 + (len(name) + 3 if take[position] == 0 else 0)
            if used and used + cost > max_chars:
                stop = True
                break
            take[position] += 1
            used += cost
        if stop:
            break
    lines: list[str] = []
    for position, (name, titles) in enumerate(sections):
        if not take[position]:
            continue
        lines.append(f"【{name}】")
        lines.extend(f"- {title}" for title in titles[: take[position]])
    return "\n".join(lines), f"课程索引（每节至多 {per_section} 门，按节轮转）"


def select_excerpt(markup: str, spec: SourceSpec, max_chars: int) -> tuple[str, str, bool]:
    """返回 (摘录, 定位说明, 是否命中节标题)。节标题优先，其次首段，最后标签剥离兜底。

    三条路径都只收完整段落；一条可用正文都取不到时抛 ``FetchError``，由调用方记入
    ``coverage.missing``——把导航串当证据喂给模型，比缺一族证据更坏。
    """
    blocks = extract_blocks(markup)
    if spec.index_per_section > 0:
        index_text, index_locator = _catalog_index(blocks, spec.index_per_section, max_chars)
        if len(index_text) >= _MIN_SECTION_CHARS:
            return index_text, index_locator, True
    matched, locator = _section_of(blocks, spec.section_keywords, max_chars)
    if matched:
        return matched, locator, True
    lead = _lead_of(blocks, max_chars)
    if len(lead) >= _MIN_SECTION_CHARS:
        return lead, spec.locator or "首段", False
    fallback = _join_whole(
        [Block("p", line) for line in strip_html(markup).split("\n") if _is_body(Block("p", line))],
        max_chars,
    )
    if len(fallback) < _MIN_SECTION_CHARS:
        raise FetchError(f"页面无可用正文（导航/栏目名不构成主体）：{spec.url}")
    return fallback, spec.locator or "去标签正文兜底", False


def build_client(
    *, proxy: str = "", tls_verify: bool = True, timeout: float = 20.0
) -> httpx.Client:
    return httpx.Client(
        timeout=timeout,
        verify=tls_verify,
        trust_env=False,
        proxy=proxy or None,
        follow_redirects=True,
        headers={"User-Agent": _USER_AGENT, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6"},
    )


def require_allowed_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise FetchError(f"只允许 https 取源：{url}")
    host = (parts.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise FetchError(f"主机不在权威方白名单内：{host or url}")


def cache_dir_for(data_root: Path, domain_name: str) -> Path:
    """取证缓存桶：``QED_DATA_ROOT/tmp/qed-tracker/evidence/<domain>/``（ADR 0011）。"""
    slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff-]+", "-", domain_name.strip()).strip("-") or "general"
    return data_root / "tmp" / "qed-tracker" / "evidence" / slug


def _cache_path(cache_dir: Path | None, url: str, suffix: str) -> Path | None:
    if cache_dir is None:
        return None
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return cache_dir / f"{digest}{suffix}"


def fetch_markup(
    client: httpx.Client, url: str, *, cache_dir: Path | None = None, suffix: str = ".html"
) -> tuple[str, bool]:
    """读取一个 allowlist 页面；命中缓存则不重抓。返回 (正文, 是否来自缓存)。"""
    require_allowed_url(url)
    path = _cache_path(cache_dir, url, suffix)
    if path is not None and path.exists():
        return path.read_text(encoding="utf-8", errors="replace"), True
    try:
        response = client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise FetchError(f"取源失败：{url}（{type(exc).__name__}: {exc}）") from exc
    text = response.text
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text, False


def _wiki_summary_excerpt(payload: dict[str, Any], spec: SourceSpec) -> tuple[str, str, bool]:
    extract = _normalize(str(payload.get("extract") or ""))
    if not extract:
        raise FetchError(f"维基摘要为空：{spec.url}")
    return extract, f"维基摘要首段「{payload.get('title') or spec.title}」", True


def fetch_source(
    client: httpx.Client,
    spec: SourceSpec,
    *,
    cache_dir: Path | None = None,
    retrieved_at: str | None = None,
) -> tuple[EvidenceSource, dict[str, Any]]:
    """抓一个页面并选段，同时返回取证行（URL、选中段、字符数、是否命中「学科设置」节）。"""
    if spec.parser == "wiki_summary":
        body, from_cache = fetch_markup(client, spec.url, cache_dir=cache_dir, suffix=".json")
        try:
            payload = json.loads(body)
        except ValueError as exc:
            raise FetchError(f"维基摘要不是合法 JSON：{spec.url}") from exc
        excerpt, locator, matched = _wiki_summary_excerpt(payload, spec)
        page_chars = len(excerpt)
    else:
        markup, from_cache = fetch_markup(client, spec.url, cache_dir=cache_dir)
        page_chars = len(strip_html(markup))
        excerpt, locator, matched = select_excerpt(markup, spec, spec.excerpt_chars or excerpt_limit("en"))
    language = detect_language(excerpt)
    excerpt = _clip_at_sentence(excerpt, spec.excerpt_chars or excerpt_limit(language)) or excerpt
    source = EvidenceSource(
        source_id=spec.source_id,
        family=spec.family,
        institution=spec.institution,
        title=spec.title,
        canonical_url=spec.url,
        retrieved_at=retrieved_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        excerpt=excerpt,
        locator=locator,
        claims=(),
        priority=spec.priority,
        language=language,
        excerpt_budget=spec.excerpt_chars,
    )
    report = {
        "source_id": spec.source_id,
        "family": spec.family,
        "url": spec.url,
        "ok": True,
        "from_cache": from_cache,
        "section_matched": matched,
        "locator": locator,
        "page_chars": page_chars,
        "excerpt_chars": len(excerpt),
        "language": language,
        "reason": "",
    }
    return source, report


def source_specs(domain_name: str, phase: str = "domain") -> tuple[SourceSpec, ...]:
    """领域名 + 段名 → 固定检索表（先验别名归一后查表；未登记的领域返回空，不猜 URL）。"""
    specs = SOURCE_SPECS.get(resolve_prior_key(domain_name), ())
    return tuple(spec for spec in specs if not spec.phase or spec.phase == phase)


@dataclass(frozen=True)
class EvidenceResult:
    sources: tuple[EvidenceSource, ...]
    coverage: tuple[dict[str, Any], ...]
    requested_families: tuple[str, ...]


def collect_evidence(
    domain_name: str,
    *,
    phase: str = "domain",
    client: httpx.Client | None = None,
    proxy: str = "",
    cache_dir: Path | None = None,
    tls_verify: bool = True,
    now: str | None = None,
) -> EvidenceResult:
    """① 步全量执行：逐 spec 抓取选段；单源失败记入 coverage 而不抛出，缺失面如实入账。

    ``phase`` 决定取哪一套检索件：段1 用单节正文摘录，段2 用跨节课程索引（同一页面、同一缓存）。
    ``proxy`` 空串即直连；非空只影响本客户端，且 ``trust_env`` 恒为 False（不跟随环境/注册表）。
    """
    specs = source_specs(domain_name, phase)
    own_client = client is None
    http_client = client or build_client(proxy=proxy, tls_verify=tls_verify)
    sources: list[EvidenceSource] = []
    coverage: list[dict[str, Any]] = []
    try:
        for spec in specs:
            try:
                source, row = fetch_source(http_client, spec, cache_dir=cache_dir, retrieved_at=now)
            except FetchError as exc:
                coverage.append(_failed_row(spec, str(exc)))
                continue
            sources.append(source)
            coverage.append(row)
    finally:
        if own_client:
            http_client.close()
    families = tuple(dict.fromkeys(spec.family for spec in specs))
    return EvidenceResult(sources=tuple(sources), coverage=tuple(coverage), requested_families=families)


def _failed_row(spec: SourceSpec, reason: str) -> dict[str, Any]:
    return {
        "source_id": spec.source_id,
        "family": spec.family,
        "url": spec.url,
        "ok": False,
        "from_cache": False,
        "section_matched": False,
        "locator": spec.locator,
        "page_chars": 0,
        "excerpt_chars": 0,
        "language": "zh",
        "reason": reason,
    }


_MIT_MATH = SourceSpec(
    source_id="mit-01",
    family="MIT",
    institution="MIT",
    title="MIT Mathematics - Undergraduate Degree Options",
    url="https://math.mit.edu/academics/undergrad",
    locator="「Degree Options」节",
    section_keywords=("Degree Options", "Curriculum"),
    priority=1,
)
_MIT_MATH_COURSES = SourceSpec(
    source_id="mit-02",
    family="MIT",
    institution="MIT",
    title="MIT Course 18 (Mathematics) - Subject Listing",
    url="https://catalog.mit.edu/subjects/18/",
    locator="「General Mathematics」课程节",
    section_keywords=("General Mathematics",),
    priority=2,
    phase="domain",
)
_MIT_EECS = SourceSpec(
    source_id="mit-03",
    family="MIT",
    institution="MIT",
    title="MIT EECS - Undergraduate Curriculum",
    url="https://www.eecs.mit.edu/academics/undergraduate-programs/curriculum/",
    locator="「Curriculum」节",
    section_keywords=("Curriculum Overview", "Curriculum", "Requirements"),
    priority=1,
)
_MIT_EECS_COURSES = SourceSpec(
    source_id="mit-04",
    family="MIT",
    institution="MIT",
    title="MIT Course 6 (EECS) - Subject Listing",
    url="https://catalog.mit.edu/subjects/6/",
    locator="「Programming & Software Engineering」课程节",
    section_keywords=("Programming & Software Engineering", "Artificial Intelligence"),
    priority=2,
    phase="domain",
)
_MIT_MATH_INDEX = replace(
    _MIT_MATH_COURSES,
    source_id="mit-02-index",
    title="MIT Course 18 (Mathematics) - Course Index",
    locator="课程索引（Course 18 全节）",
    section_keywords=(),
    phase="courses",
    index_per_section=10,
    excerpt_chars=3600,
)
_MIT_EECS_INDEX = replace(
    _MIT_EECS_COURSES,
    source_id="mit-04-index",
    title="MIT Course 6 (EECS) - Course Index",
    locator="课程索引（Course 6 全节）",
    section_keywords=(),
    phase="courses",
    index_per_section=3,
    excerpt_chars=3200,
)
_TSINGHUA_MATH = SourceSpec(
    source_id="tsinghua-01",
    family="Tsinghua",
    institution="Tsinghua",
    title="清华大学数学科学系 - 本科生教学 / 专业介绍",
    url="https://www.math.tsinghua.edu.cn/jyjx/bksjx/zyjs.htm",
    locator="「教育培养」节（专业介绍页）",
    section_keywords=("专业介绍", "培养目标", "教育培养", "学制"),
    priority=1,
)
_TSINGHUA_CS = SourceSpec(
    source_id="tsinghua-02",
    family="Tsinghua",
    institution="Tsinghua",
    title="清华大学计算机系 - 基础与实验教学部",
    url="https://www.cs.tsinghua.edu.cn/jgsz/jcysyjxb.htm",
    locator="「基础与实验教学部」节",
    section_keywords=("基础与实验教学部", "课程", "教学"),
    priority=1,
)
_WIKI_MATH = SourceSpec(
    source_id="wiki-01",
    family="wikipedia",
    institution="Wikipedia",
    title="数学分析（中文维基百科首段）",
    url="https://zh.wikipedia.org/api/rest_v1/page/summary/数学分析",
    locator="维基 REST 摘要",
    parser="wiki_summary",
    priority=0,
)
_WIKI_CS = SourceSpec(
    source_id="wiki-02",
    family="wikipedia",
    institution="Wikipedia",
    title="计算机科学（中文维基百科首段）",
    url="https://zh.wikipedia.org/api/rest_v1/page/summary/计算机科学",
    locator="维基 REST 摘要",
    parser="wiki_summary",
    priority=0,
)

SOURCE_SPECS: dict[str, tuple[SourceSpec, ...]] = {
    "高等数学": (_WIKI_MATH, _MIT_MATH, _MIT_MATH_COURSES, _MIT_MATH_INDEX, _TSINGHUA_MATH),
    "计算机科学与技术": (_WIKI_CS, _MIT_EECS, _MIT_EECS_COURSES, _MIT_EECS_INDEX, _TSINGHUA_CS),
}
"""固定检索表（键为先验规范名，与 ``priors.DOMAIN_PRIOR_ALIASES`` 共用归一）。

URL 与选段关键词由 2026-10-27 人工取证逐一核实（探针 ``tmp/q90_evidence_probe.py``，
报告 ``tmp/_q90_probe*.txt``）：清华计算机系「本科生教学」页取到的是 PDF 阅读器提示与
课程停开公告，「培养方案」是分页栏目页，均不构成主体介绍，故改用「基础与实验教学部」页。
"""
