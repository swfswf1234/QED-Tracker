"""QED-084 W-4/W-5 核验池与形状三问：把提名教程变成「逐本证真」的候选集，并判够不够。

第① 步（提名，模型）与第⑤ 步（成套，模型）之间的确定性中段：`build_pool` 只做**检索与证真**，
不做取舍判断，也不写资源事实——命中即真，命不中即入 `missing` 如实入账；`assess_shape` 只判
套形状是否齐（可枚举的三问），覆盖判定不在本件（段2 无知识点清单，随 Q84-l 待裁）。

名义口径：一条提名 = 一个教程（教材 1~3 册 + 配套习题册或题解册 1 册，一一对应）。教材本身
即「教材 + 习题集」合体时（提名声明 `exercises_included`），该教材行 roles 落
`textbook + exercises`，习题侧视为已满足，不另配册。
line_id 编码教程号与侧别（`T1-B1`＝1 号教程第 1 册教材，`T1-E`＝1 号教程的习题侧），
整理步据此检查「教材与习题同属一个教程」。

匹配口径沿用 QED-079 口径 6：书名 + 作者 + 语言为关键段，出版社 / 版次 / 年份只作辅助线索；
书名以 `original_title`（原著原名）为准，因为中文书名多译名、且 OL/IA 的中文书目面极薄
（实测见 `tmp/q99-pool-probe/report.txt`：中文题名检索 OpenLibrary 零命中）。

provider 只经 `search()` 协议注入，本模块不自己开客户端；真实出网由调用方按
`settings.proxy` 建 provider（见 `default_providers`）。
"""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from qed_tracker.models import Candidate


class SearchProvider(Protocol):
    """核验池只用到 provider 的检索面（`providers.books.BookProvider` 的子集）。"""

    def search(self, query: str, limit: int = 10) -> list[Candidate]: ...


@dataclass(frozen=True)
class VerifiedLine:
    """一条证真书目：教程归属 + 提名意图 + 命中的 provider 事实 + 依据 URL。"""

    line_id: str
    tutorial_no: str
    """所属教程号（与提名一致）：整理步靠它检查教材与习题是否一一对应。"""
    side: str
    """`textbook`（教材侧）或 `exercise`（习题册 / 题解册侧）。"""
    title: str
    original_title: str
    authors: tuple[str, ...]
    author_entries: tuple[dict[str, str], ...]
    roles: tuple[str, ...]
    part: str
    language: str
    tier: str
    why: str
    provider: str
    provider_id: str
    verified_title: str
    verified_authors: tuple[str, ...]
    verified_language: str
    publisher: str
    edition: str
    year: str
    description: str
    page_url: str
    availability: str
    alternatives: tuple[dict[str, str], ...] = ()
    """同一本书在其它 provider 上的等价命中（provider / provider_id / page_url）。"""


@dataclass(frozen=True)
class PoolResult:
    lines: tuple[VerifiedLine, ...]
    missing: tuple[dict[str, Any], ...]
    calls: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    """逐次 provider 调用账（provider / line_id / query / hits / kept / elapsed_ms / error），供取证回读。"""


_LANG_CODES = {
    "eng": "en",
    "english": "en",
    "en": "en",
    "chi": "zh",
    "chinese": "zh",
    "zho": "zh",
    "zh": "zh",
    "cn": "zh",
}

_PUNCT = re.compile(r"[^0-9a-z一-鿿]+")


def normalize_language(raw: object) -> str:
    """把 provider 的脏语言字段归一成 `en` / `zh` / `en,zh` / ``（未知）/ 原码小写。

    实测形态：`eng`、`English`、`chi`、`['eng', 'chi']`、`''`、`dut`（见 q99 探针报告）。
    """
    text = str(raw or "").strip()
    if not text:
        return ""
    codes: list[str] = []
    for token in re.split(r"[^A-Za-z]+", text):
        code = _LANG_CODES.get(token.lower())
        if code and code not in codes:
            codes.append(code)
    if codes:
        return ",".join(codes)
    return text.lower()[:7]


def _norm(text: object) -> str:
    return _PUNCT.sub(" ", str(text or "").lower()).strip()


def _surname(name: object) -> str:
    """取姓氏（归一小写，供匹配）：空白分词的最后一段（`Elias M. Stein` → `stein`）。"""
    tokens = [token for token in _norm(name).split() if token]
    return tokens[-1] if tokens else _norm(name)


def _surname_literal(name: object) -> str:
    """取姓氏原样（供检索词，大小写是书目面的有效信号）。"""
    tokens = [token for token in re.split(r"\s+", str(name or "").strip()) if token]
    return tokens[-1] if tokens else str(name or "").strip()


_COMPANION_TOKENS = frozenset({
    "solution", "solutions", "manual", "manuals", "problems", "exercise", "exercises",
    "workbook", "study", "answer", "answers",
    "解答", "题解", "习题", "答案", "指南", "手册",
})
"""配套册标记：教材与它的习题册 / 题解册是两本书，标题里出现这些词的不得互相冒充证真。"""

_TITLE_EXTRA_TOKENS = 2
"""书名短的一侧最多可少这么多个词（卷次 / 版次 / 简写副题），再多就按「另一本书」处理。"""


def _title_matches(original: str, verified: str) -> bool:
    want, got = _norm(original), _norm(verified)
    if not want or not got:
        return False
    want_tokens, got_tokens = set(want.split()), set(got.split())
    if (want_tokens & _COMPANION_TOKENS) - got_tokens:
        return False
    if (got_tokens & _COMPANION_TOKENS) - want_tokens:
        return False
    if want in got:
        return True
    if got not in want:
        return False
    return len(want_tokens - got_tokens) <= _TITLE_EXTRA_TOKENS


def _author_matches(authors: Sequence[str], verified_authors: Sequence[str]) -> bool:
    haystack = " ".join(_norm(name) for name in verified_authors)
    for author in authors:
        surname = _surname(author)
        if surname and re.search(rf"(?:^|\s){re.escape(surname)}(?:\s|$)", haystack):
            return True
    return False


def _language_ok(requested: str, row_language: str) -> bool:
    if not requested:
        return True
    available = {code for code in normalize_language(row_language).split(",") if code}
    return not available or requested in available


def _rejection(book: dict[str, Any], candidate: Candidate, requested: str) -> str:
    """口径 6 三问：书名、作者、语言。返回失败原因码，空串即通过。"""
    if not _title_matches(str(book.get("original_title", "")), candidate.title):
        return "书名不符"
    names = [str(author.get("name", "")) for author in book.get("authors", [])]
    if not _author_matches(names, candidate.authors):
        return "作者不符"
    if not _language_ok(requested, candidate.language):
        return "语言不符"
    return ""


def _prefer(matches: list[tuple[str, Candidate]]) -> tuple[str, Candidate]:
    """多面/多条命中时优先带介绍文本的（官方介绍是最优 summary 来源），其次保持 provider 顺序。"""
    return max(matches, key=lambda pair: 1 if (pair[1].description or "").strip() else 0)


def default_providers(*, proxy: str = "", timeout: float = 25.0,
                      tls_verify: bool = True) -> list[tuple[str, Any]]:
    """生产用 provider 对：OpenLibrary 在前（元数据厚），InternetArchive 在后（可得性强）。"""
    from qed_tracker.providers.books import InternetArchiveProvider, OpenLibraryProvider

    return [
        ("open_library", OpenLibraryProvider(proxy=proxy, timeout=timeout, tls_verify=tls_verify)),
        ("internet_archive", InternetArchiveProvider(proxy=proxy, timeout=timeout, tls_verify=tls_verify)),
    ]


def _tutorial_books(
    tutorial: dict[str, Any],
) -> list[tuple[str, str, tuple[str, ...], dict[str, Any]]]:
    """把一个提名教程摊成待核验的书目：教材各册在前，习题侧在后。"""
    tutorial_no = str(tutorial.get("tutorial_no", "")).strip()
    books: list[tuple[str, str, tuple[str, ...], dict[str, Any]]] = []
    for index, book in enumerate(tutorial.get("textbook") or (), 1):
        roles = ("textbook", "exercises") if book.get("exercises_included") else ("textbook",)
        books.append((f"T{tutorial_no}-B{index}", "textbook", roles, book))
    exercise = tutorial.get("exercise")
    if isinstance(exercise, dict):
        role = str(tutorial.get("exercise_role", "exercises")).strip() or "exercises"
        books.append((f"T{tutorial_no}-E", "exercise", (role,), exercise))
    return books


def build_pool(
    tutorials: Sequence[dict[str, Any]],
    *,
    providers: Sequence[tuple[str, SearchProvider]],
    limit: int = 3,
) -> PoolResult:
    """逐本核验提名教程：命中即成 `VerifiedLine`，命不中入 `missing` 并写明原因。

    同名书在不同教程里重复提名时各自成行（line_id 带教程号），保证「教材 ↔ 习题」的
    一一对应不被跨教程去重打散。
    """
    lines: list[VerifiedLine] = []
    missing: list[dict[str, Any]] = []
    calls: list[dict[str, Any]] = []

    for tutorial in tutorials:
        tutorial_no = str(tutorial.get("tutorial_no", "")).strip()
        tier = str(tutorial.get("tier", ""))
        why = str(tutorial.get("why", ""))
        for line_id, side, roles, book in _tutorial_books(tutorial):
            verified = _verify_book(
                line_id, tutorial_no=tutorial_no, side=side, roles=roles, book=book,
                tier=tier, why=why, providers=providers, limit=limit, calls=calls, missing=missing,
            )
            if verified is not None:
                lines.append(verified)

    return PoolResult(lines=tuple(lines), missing=tuple(missing), calls=tuple(calls))


def _verify_book(
    line_id: str,
    *,
    tutorial_no: str,
    side: str,
    roles: tuple[str, ...],
    book: dict[str, Any],
    tier: str,
    why: str,
    providers: Sequence[tuple[str, SearchProvider]],
    limit: int,
    calls: list[dict[str, Any]],
    missing: list[dict[str, Any]],
) -> VerifiedLine | None:
    entries = tuple(
        {"name": str(author.get("name", "")), "role": str(author.get("role", "author"))}
        for author in book.get("authors", [])
    )
    names = [entry["name"] for entry in entries]
    if not any(name.strip() for name in names):
        missing.append({
            "line_id": line_id,
            "tutorial_no": tutorial_no,
            "side": side,
            "original_title": book.get("original_title", ""),
            "reason": "作者缺失（无法按书名+作者证真）",
        })
        return None
    query = f"{book.get('original_title', '')} {_surname_literal(names[0])}".strip()
    requested = normalize_language(book.get("language", ""))
    matches: list[tuple[str, Candidate]] = []
    rejections: list[str] = []
    total_hits = 0
    errored: list[str] = []

    for provider_name, provider in providers:
        started = time.monotonic()
        row: dict[str, Any] = {"line_id": line_id, "provider": provider_name, "query": query}
        try:
            candidates = list(provider.search(query, limit=limit))
        except Exception as exc:  # noqa: BLE001 - 单面失败入账，不中断整池
            row.update(hits=0, kept=0, error=f"{type(exc).__name__}: {str(exc)[:160]}",
                       elapsed_ms=int((time.monotonic() - started) * 1000))
            calls.append(row)
            errored.append(provider_name)
            continue
        total_hits += len(candidates)
        kept = 0
        for candidate in candidates:
            reason = _rejection(book, candidate, requested)
            if reason:
                rejections.append(reason)
                continue
            kept += 1
            matches.append((provider_name, candidate))
        row.update(hits=len(candidates), kept=kept,
                   elapsed_ms=int((time.monotonic() - started) * 1000))
        calls.append(row)

    if not matches:
        missing.append({
            "line_id": line_id,
            "tutorial_no": tutorial_no,
            "side": side,
            "original_title": book.get("original_title", ""),
            "reason": _miss_reason(total_hits, rejections, errored, len(providers)),
        })
        return None

    provider_name, candidate = _prefer(matches)
    others = tuple(
        {"provider": name, "provider_id": row.provider_id, "page_url": row.page_url}
        for name, row in matches if not (name == provider_name and row is candidate)
    )
    return VerifiedLine(
        line_id=line_id,
        tutorial_no=tutorial_no,
        side=side,
        title=str(book.get("title", "")),
        original_title=str(book.get("original_title", "")),
        authors=tuple(names),
        author_entries=entries,
        roles=roles,
        part=str(book.get("part", "") or "全本"),
        language=str(book.get("language", "")),
        tier=tier,
        why=why,
        provider=provider_name,
        provider_id=candidate.provider_id,
        verified_title=candidate.title,
        verified_authors=tuple(candidate.authors),
        verified_language=normalize_language(candidate.language),
        publisher=(candidate.publisher or "")[:200],
        edition=(candidate.edition or "")[:100],
        year=str(candidate.year or ""),
        description=(candidate.description or "").strip(),
        page_url=candidate.page_url,
        availability=str(getattr(candidate.availability, "value", candidate.availability) or ""),
        alternatives=others,
    )


def _miss_reason(total_hits: int, rejections: list[str], errored: list[str], provider_count: int) -> str:
    """缺口归因分三档：面全塌 / 有命中但被口径 6 刷掉 / 干净无命中。"""
    if provider_count and len(errored) == provider_count:
        return f"核验面不可达（{'、'.join(errored)}）"
    if total_hits:
        dominant = max(set(rejections), key=rejections.count)
        return f"{dominant}（{total_hits} 条命中均未过口径 6）"
    return "无命中"


# ---------------- W-5 充分性判定（五步链第③ 步：形状三问） ----------------

_TIERS = ("introductory", "comprehensive", "supplement")
"""教程意图三档，与 `prompt_lab.templates._NOMINATION_TIERS` 同值域。"""

_HARD_TIERS = ("introductory", "comprehensive")
"""三问之①②：基础入门与全面深度两套主教材缺一不可（O-6）。"""

_EXERCISE_SIDE_ROLES = ("exercises", "solutions")
"""三问之③：习题侧（习题册或题解册）为必检项——教材自带习题时以题解册承接（2026-11-01 裁决）。

「教材 + 习题集」合体的书（roles 含 textbook 与 exercises）同样算习题侧已满足：这是既有
`roles` 多值口径（教材本身含成体系习题 → `exercise_ref` 可为 null），2026-11-01 用户追补。
"""


@dataclass(frozen=True)
class ShapeAssessment:
    """核验池的形状账：够不够由代码判，覆盖判定不在本件（缺料，随 Q84-l）。"""

    missing_tiers: tuple[str, ...]
    missing_roles: tuple[str, ...]
    soft_gaps: tuple[str, ...]
    by_tier: dict[str, tuple[str, ...]]

    @property
    def sufficient(self) -> bool:
        return not self.missing_tiers and not self.missing_roles


def assess_shape(lines: Sequence[VerifiedLine]) -> ShapeAssessment:
    """三问只问核验过的行：假书不算数，缺位就如实缺位。"""
    textbooks = [line for line in lines if line.side == "textbook"]
    by_tier = {
        tier: tuple(line.line_id for line in textbooks if line.tier == tier)
        for tier in _TIERS
    }
    missing_tiers = tuple(
        tier for tier in _HARD_TIERS
        if not any(line.tier == tier and "textbook" in line.roles for line in textbooks)
    )
    exercise_ok = any(set(line.roles) & set(_EXERCISE_SIDE_ROLES) for line in lines)
    missing_roles = () if exercise_ok else ("exercises",)
    soft_gaps = () if any("solutions" in line.roles for line in lines) else ("solutions",)
    return ShapeAssessment(
        missing_tiers=missing_tiers,
        missing_roles=missing_roles,
        soft_gaps=soft_gaps,
        by_tier=by_tier,
    )


_POOL_DESCRIPTION_MAX = 160
"""整理步（第⑤ 步）里每条介绍的字上限：15 行 × 160 字是本地模型单次上下文的可用余量。"""


def pool_view(lines: Sequence[VerifiedLine]) -> list[dict[str, Any]]:
    """第⑤ 步看到的核验集：只给选书与回填所需字段，介绍截断控预算。

    这里是 `prompt_lab` 与核验池之间唯一的数据面——整理步只认 `line_id`，书目事实由它回填；
    `tutorial_no` / `side` 是代码判「教材与习题一一对应」的依据。
    """
    return [
        {
            "line_id": line.line_id,
            "tutorial_no": line.tutorial_no,
            "side": line.side,
            "title": line.title,
            "original_title": line.original_title,
            "authors": [dict(entry) for entry in line.author_entries],
            "roles": list(line.roles),
            "tier": line.tier,
            "part": line.part,
            "language": line.language,
            "verified_title": line.verified_title,
            "verified_language": line.verified_language,
            "publisher": line.publisher,
            "edition": line.edition,
            "year": line.year,
            "description": line.description[:_POOL_DESCRIPTION_MAX],
            "provider": line.provider,
            "provider_id": line.provider_id,
            "page_url": line.page_url,
        }
        for line in lines
    ]


def nudge_from(assessment: ShapeAssessment, tutorials: Sequence[dict[str, Any]],
               *, limit: int = 20) -> dict[str, Any]:
    """第④ 步降级补提名的入参：缺口 + 已提名过的原名/姓氏，避免同一批假书再提名一遍。"""
    avoid: list[str] = []
    for tutorial in tutorials:
        books = list(tutorial.get("textbook") or ())
        exercise = tutorial.get("exercise")
        if isinstance(exercise, dict):
            books.append(exercise)
        for book in books:
            keys = [str(book.get("original_title", "")).strip()]
            keys += [_surname_literal(author.get("name", "")) for author in book.get("authors", [])]
            avoid.extend(value for value in keys if value and value not in avoid)
    return {
        "missing_tiers": list(assessment.missing_tiers),
        "missing_roles": list(assessment.missing_roles),
        "avoid": list(dict.fromkeys(avoid))[:limit],
    }
