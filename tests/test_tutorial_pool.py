"""QED-084 W-4 核验池：教程提名 → provider 逐本证真 → 依据 URL。

硬约束取自 QED-079 口径 6：书名 + 作者 + 语言为关键段，出版社/版次/年份只作辅助线索；
命不中即如实入 `missing`，绝不猜。默认测试零公网——`build_pool` 只依赖 provider 的
`search()`，一律用桩件替换；协议形状的真实取证见 `tmp/q99_pool_probe.py`。

QED-084 段3 改造后：一条提名 = 一个教程（教材 1~3 册 + 可选习题侧），line_id 编码为
`T{tutorial_no}-B{k}`（教材第 k 册）与 `T{tutorial_no}-E`（习题侧）。
"""

from __future__ import annotations

from typing import Any

import pytest

from qed_tracker.application.tutorial_pool import (
    VerifiedLine,
    assess_shape,
    build_pool,
    normalize_language,
    nudge_from,
    pool_view,
)
from qed_tracker.models import Availability, Candidate


def _book(title: str = "实分析", original_title: str = "Real Analysis",
          authors=(("Elias M. Stein", "author"), ("Shakarchi", "author")),
          language: str = "en", part: str = "全本") -> dict[str, Any]:
    return {
        "title": title,
        "original_title": original_title,
        "authors": [{"name": name, "role": role} for name, role in authors],
        "language": language,
        "part": part,
    }


def _tut(tutorial_no: str = "1", *, tier: str = "comprehensive", why: str = "经典教材",
         textbooks: tuple[dict[str, Any], ...] | None = None,
         exercise: dict[str, Any] | None = None,
         exercise_role: str = "exercises") -> dict[str, Any]:
    return {
        "tutorial_no": tutorial_no,
        "tier": tier,
        "why": why,
        "textbook": list(textbooks if textbooks is not None else (_book(),)),
        "exercise": exercise,
        "exercise_role": exercise_role,
    }


def _cand(provider: str, provider_id: str, title: str, authors: tuple[str, ...], *,
          language: str = "eng", year: str = "2003", publisher: str = "Princeton University Press",
          edition: str = "", page_url: str = "", description: str = "") -> Candidate:
    return Candidate(
        provider=provider,
        provider_id=provider_id,
        title=title,
        authors=authors,
        language=language,
        year=year,
        publisher=publisher,
        edition=edition,
        page_url=page_url or f"https://example.org/{provider_id}",
        availability=Availability.METADATA_ONLY,
        description=description,
    )


class StubProvider:
    """只实现 search()：返回预设候选，并记录收到的检索词（可按键排序作答）。"""

    def __init__(self, name: str, candidates: tuple[Candidate, ...] | dict[str, Candidate] = (),
                 error: str = "") -> None:
        self.name = name
        self._candidates = candidates
        self._error = error
        self.queries: list[str] = []

    def search(self, query: str, limit: int = 10) -> list[Candidate]:
        self.queries.append(query)
        if self._error:
            raise RuntimeError(self._error)
        if isinstance(self._candidates, dict):
            hit = self._candidates.get(query)
            return [hit] if hit is not None else []
        return list(self._candidates)[:limit]

    def close(self) -> None:  # pragma: no cover - 桩件无需资源
        pass


def _result(tutorials, providers):
    return build_pool(tutorials, providers=providers)


def test_hit_becomes_verified_line_with_basis_fields() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Elias M. Stein", "Shakarchi"),
                description="An introduction to real analysis.")
    result = _result([_tut()], [("open_library", StubProvider("open_library", (row,)))])

    assert len(result.lines) == 1
    line = result.lines[0]
    assert line.line_id == "T1-B1"
    assert line.tutorial_no == "1" and line.side == "textbook"
    assert line.part == "全本"
    assert line.provider == "open_library"
    assert line.provider_id == "OL:1"
    assert line.verified_title == "Real Analysis"
    assert line.publisher == "Princeton University Press"
    assert line.year == "2003"
    assert line.description == "An introduction to real analysis."
    assert line.page_url.startswith("https://")
    assert result.missing == ()


def test_query_is_original_title_plus_first_surname() -> None:
    provider = StubProvider("open_library")
    _result([_tut(textbooks=(_book(authors=(("Elias M. Stein", "author"),)),))],
            [("open_library", provider)])
    assert provider.queries == ["Real Analysis Stein"]


def test_title_mismatch_is_not_verified() -> None:
    row = _cand("open_library", "OL:1", "Fourier Analysis", ("Stein",))
    result = _result([_tut()], [("open_library", StubProvider("open_library", (row,)))])
    assert result.lines == ()
    assert result.missing[0]["reason"].startswith("书名")
    assert result.missing[0]["line_id"] == "T1-B1"
    assert result.missing[0]["tutorial_no"] == "1"
    assert result.missing[0]["side"] == "textbook"


def test_solutions_manual_is_not_verified_by_its_textbook() -> None:
    """题解册与教材是两本书：命中记录的书名只是少了配套册标记，不算「有这本书」。"""
    hits = {
        "Real Analysis Stein": _cand("open_library", "OL:1", "Real Analysis", ("Stein",)),
        "Student Solutions Manual for Stewart's Calculus Stewart": _cand(
            "open_library", "OL:2", "Calculus", ("Stewart",)),
    }
    exercise = _book(title="学生习题解答手册",
                     original_title="Student Solutions Manual for Stewart's Calculus",
                     authors=(("James Stewart", "author"),))
    result = _result([_tut(exercise=exercise)], [("open_library", StubProvider("open_library", hits))])

    assert [line.line_id for line in result.lines] == ["T1-B1"]
    assert result.missing[0]["line_id"] == "T1-E"
    assert result.missing[0]["reason"].startswith("书名")


def test_textbook_is_not_verified_by_its_solutions_manual() -> None:
    """反方向同理：教材提名不得拿题解册的记录充数。"""
    row = _cand("open_library", "OL:2", "Solutions Manual for Real Analysis", ("Stein",))
    result = _result([_tut()], [("open_library", StubProvider("open_library", (row,)))])

    assert result.lines == ()
    assert result.missing[0]["reason"].startswith("书名")


def test_title_tail_tolerance_keeps_volume_and_subtitle_matches() -> None:
    """卷次 / 副题这类书名尾巴（≤2 词）仍按同一本书核验。"""
    hits = {
        "Calculus (Early Transcendentals) Smith": _cand(
            "open_library", "OL:1", "Calculus", ("Smith",)),
        "Calculus Vol. 1 Smith": _cand("open_library", "OL:2", "Calculus", ("Smith",)),
    }
    books = (
        _book(original_title="Calculus (Early Transcendentals)", authors=(("Smith", "author"),)),
        _book(original_title="Calculus Vol. 1", authors=(("Smith", "author"),), part="上册"),
    )
    result = _result([_tut(textbooks=books)], [("open_library", StubProvider("open_library", hits))])

    assert [line.line_id for line in result.lines] == ["T1-B1", "T1-B2"]


def test_author_mismatch_is_not_verified() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Zygmund",))
    result = _result([_tut()], [("open_library", StubProvider("open_library", (row,)))])
    assert result.lines == ()
    assert result.missing[0]["reason"].startswith("作者")


def test_language_mismatch_is_not_verified() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Stein",), language="eng")
    result = _result([_tut(textbooks=(_book(language="zh"),))],
                     [("open_library", StubProvider("open_library", (row,)))])
    assert result.lines == ()
    assert result.missing[0]["reason"].startswith("语言")


def test_bilingual_row_satisfies_zh_request() -> None:
    row = _cand("internet_archive", "IA:1", "Real Analysis", ("Stein",), language="['eng', 'chi']")
    result = _result([_tut(textbooks=(_book(language="zh"),))],
                     [("internet_archive", StubProvider("internet_archive", (row,)))])
    assert len(result.lines) == 1
    assert result.lines[0].verified_language == "en,zh"


def test_second_provider_fills_when_first_misses() -> None:
    row = _cand("internet_archive", "IA:9", "Real Analysis: Measure Theory", ("Stein",))
    result = _result(
        [_tut()],
        [("open_library", StubProvider("open_library")),
         ("internet_archive", StubProvider("internet_archive", (row,)))],
    )
    assert len(result.lines) == 1
    assert result.lines[0].provider == "internet_archive"
    assert result.lines[0].provider_id == "IA:9"


def test_same_book_across_providers_keeps_alternatives() -> None:
    ol = _cand("open_library", "OL:1", "Real Analysis", ("Stein",), page_url="https://openlibrary.org/W/1")
    ia = _cand("internet_archive", "IA:1", "Real Analysis", ("Stein",), page_url="https://archive.org/details/x")
    result = _result(
        [_tut()],
        [("open_library", StubProvider("open_library", (ol,))),
         ("internet_archive", StubProvider("internet_archive", (ia,)))],
    )
    assert len(result.lines) == 1
    assert result.lines[0].provider == "open_library"
    assert [entry["provider"] for entry in result.lines[0].alternatives] == ["internet_archive"]


def test_multi_volume_textbook_gets_one_line_per_volume() -> None:
    def provider_for(name: str, hits: dict[str, Candidate]) -> StubProvider:
        return StubProvider(name, hits)

    hits = {
        "Calculus Vol. 1 Smith": _cand("open_library", "OL:V1", "Calculus Vol. 1", ("Smith",)),
        "Calculus Vol. 2 Smith": _cand("open_library", "OL:V2", "Calculus Vol. 2", ("Smith",)),
    }
    books = (
        _book(title="微积分 上册", original_title="Calculus Vol. 1", authors=(("Smith", "author"),), part="上册"),
        _book(title="微积分 下册", original_title="Calculus Vol. 2", authors=(("Smith", "author"),), part="下册"),
    )
    result = _result([_tut(textbooks=books)], [("open_library", provider_for("open_library", hits))])
    assert [line.line_id for line in result.lines] == ["T1-B1", "T1-B2"]
    assert [line.part for line in result.lines] == ["上册", "下册"]


def test_exercise_side_gets_e_encoding_and_its_role() -> None:
    hits = {
        "Real Analysis Stein": _cand("open_library", "OL:1", "Real Analysis", ("Stein",)),
        "Problems in Real Analysis Shakarchi": _cand(
            "open_library", "OL:2", "Problems in Real Analysis", ("Shakarchi",)),
    }
    exercise = _book(title="实分析习题集", original_title="Problems in Real Analysis",
                     authors=(("Shakarchi", "author"),))
    result = _result(
        [_tut(exercise=exercise, exercise_role="solutions")],
        [("open_library", StubProvider("open_library", hits))],
    )
    by_id = {line.line_id: line for line in result.lines}
    assert set(by_id) == {"T1-B1", "T1-E"}
    assert by_id["T1-E"].side == "exercise"
    assert by_id["T1-E"].roles == ("solutions",)


def test_tutorial_without_exercise_side_is_allowed() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Stein",))
    result = _result([_tut(exercise=None)], [("open_library", StubProvider("open_library", (row,)))])
    assert [line.line_id for line in result.lines] == ["T1-B1"]
    assert all(line.side == "textbook" for line in result.lines)


def test_self_contained_textbook_gets_both_roles() -> None:
    """教材即「教材 + 习题集」合体：声明 exercises_included 后该行 roles 落 textbook + exercises。"""
    row = _cand("open_library", "OL:1", "Real Analysis", ("Stein",))
    book = {**_book(), "exercises_included": True}
    result = _result([_tut(textbooks=(book,), exercise=None)],
                     [("open_library", StubProvider("open_library", (row,)))])
    assert [line.roles for line in result.lines] == [("textbook", "exercises")]


def test_self_contained_textbook_satisfies_exercise_side() -> None:
    assessment = assess_shape([
        _line("T1-B1", tutorial_no="1", tier="introductory", roles=("textbook", "exercises")),
        _line("T2-B1", tutorial_no="2"),
    ])
    assert assessment.missing_roles == ()
    assert assessment.soft_gaps == ("solutions",)  # 无独立题解册仍记软缺口
    assert assessment.sufficient


def test_authorless_exercise_is_missing_without_provider_calls() -> None:
    """习题侧允许无作者（提名层不逼模型编作者），但无作者无法证真：直接入 missing、不查 provider。"""
    provider = StubProvider("open_library", (_cand("open_library", "OL:1", "Real Analysis", ("Stein",)),))
    exercise = _book(title="习题解答", original_title="Solutions Manual", authors=())
    result = _result([_tut(exercise=exercise)], [("open_library", provider)])
    assert [line.line_id for line in result.lines] == ["T1-B1"]
    assert result.missing == ({
        "line_id": "T1-E",
        "tutorial_no": "1",
        "side": "exercise",
        "original_title": "Solutions Manual",
        "reason": "作者缺失（无法按书名+作者证真）",
    },)
    assert provider.queries == ["Real Analysis Stein"]


def test_same_book_in_two_tutorials_keeps_both_lines() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Stein",))
    result = _result(
        [_tut("1", tier="introductory"), _tut("2", tier="comprehensive")],
        [("open_library", StubProvider("open_library", (row,)))],
    )
    assert [line.line_id for line in result.lines] == ["T1-B1", "T2-B1"]


def test_row_with_description_is_preferred() -> None:
    bare = _cand("open_library", "OL:1", "Real Analysis", ("Stein",), description="")
    rich = _cand("open_library", "OL:2", "Real Analysis", ("Stein",), description="Official publisher blurb.")
    result = _result([_tut()], [("open_library", StubProvider("open_library", (bare, rich)))])
    assert result.lines[0].provider_id == "OL:2"
    assert result.lines[0].description == "Official publisher blurb."


def test_provider_error_is_recorded_not_raised() -> None:
    result = _result([_tut()], [("open_library", StubProvider("open_library", error="timed out"))])
    assert result.lines == ()
    assert result.missing[0]["reason"].startswith("核验面不可达")
    call = result.calls[0]
    assert call["provider"] == "open_library" and call["error"]


def test_no_tutorials_gives_empty_pool_without_error() -> None:
    result = _result([], [])
    assert result.lines == () and result.missing == () and result.calls == ()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("eng", "en"),
        ("English", "en"),
        ("eng;en", "en"),
        ("chi", "zh"),
        ("zho", "zh"),
        ("['eng', 'chi']", "en,zh"),
        ("", ""),
        ("dut", "dut"),
    ],
)
def test_normalize_language(raw: str, expected: str) -> None:
    assert normalize_language(raw) == expected


# ---------------- W-5 形状三问（确定性判定） ----------------


def _line(line_id: str, *, tutorial_no: str = "1", side: str = "textbook",
          tier: str = "comprehensive", roles=("textbook",), part: str = "全本") -> VerifiedLine:
    return VerifiedLine(
        line_id=line_id,
        tutorial_no=tutorial_no,
        side=side,
        title="书名",
        original_title="Original Title",
        authors=("Stein",),
        author_entries=({"name": "Elias M. Stein", "role": "author"},),
        roles=tuple(roles),
        part=part,
        language="en",
        tier=tier,
        why="",
        provider="open_library",
        provider_id=f"OL:{line_id}",
        verified_title="Original Title",
        verified_authors=("Stein",),
        verified_language="en",
        publisher="Princeton University Press",
        edition="",
        year="2003",
        description="",
        page_url=f"https://example.org/{line_id}",
        availability="",
    )


def test_hit_carries_nominated_tier() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Elias M. Stein",))
    result = _result([_tut(tier="introductory")],
                     [("open_library", StubProvider("open_library", (row,)))])
    assert result.lines[0].tier == "introductory"


def test_three_questions_all_filled_is_sufficient() -> None:
    assessment = assess_shape([
        _line("T1-B1", tutorial_no="1", tier="introductory"),
        _line("T2-B1", tutorial_no="2", tier="comprehensive"),
        _line("T1-E", tutorial_no="1", side="exercise", tier="introductory", roles=("exercises",)),
        _line("T2-E", tutorial_no="2", side="exercise", tier="comprehensive", roles=("solutions",)),
    ])
    assert assessment.sufficient
    assert assessment.missing_tiers == () and assessment.missing_roles == ()
    assert assessment.soft_gaps == ()
    assert assessment.by_tier == {
        "introductory": ("T1-B1",),
        "comprehensive": ("T2-B1",),
        "supplement": (),
    }


def test_missing_introductory_is_a_hard_gap() -> None:
    assessment = assess_shape([
        _line("T2-B1", tutorial_no="2"),
        _line("T1-E", tutorial_no="1", side="exercise", roles=("exercises",)),
    ])
    assert not assessment.sufficient
    assert assessment.missing_tiers == ("introductory",)
    assert assessment.missing_roles == ()


def test_introductory_slot_needs_a_textbook_side() -> None:
    """习题侧标成 introductory 不算入门教材到位——三问认的是教材侧。"""
    assessment = assess_shape([
        _line("T1-E", tutorial_no="1", side="exercise", tier="introductory", roles=("solutions",)),
        _line("T2-B1", tutorial_no="2"),
    ])
    assert assessment.missing_tiers == ("introductory",)


def test_exercise_side_is_required_and_solutions_is_best_effort() -> None:
    assessment = assess_shape([
        _line("T1-B1", tutorial_no="1", tier="introductory"),
        _line("T2-B1", tutorial_no="2"),
    ])
    assert assessment.missing_roles == ("exercises",)
    assert assessment.soft_gaps == ("solutions",)
    assert not assessment.sufficient


def test_solutions_row_also_satisfies_the_exercise_side() -> None:
    assessment = assess_shape([
        _line("T1-B1", tutorial_no="1", tier="introductory"),
        _line("T2-B1", tutorial_no="2"),
        _line("T1-E", tutorial_no="1", side="exercise", tier="introductory", roles=("solutions",)),
    ])
    assert assessment.missing_roles == ()
    assert assessment.soft_gaps == ()
    assert assessment.sufficient


def test_empty_pool_fails_all_three_questions() -> None:
    assessment = assess_shape([])
    assert assessment.missing_tiers == ("introductory", "comprehensive")
    assert assessment.missing_roles == ("exercises",)
    assert not assessment.sufficient


def test_nudge_carries_gaps_and_avoids_repeat_nominations() -> None:
    assessment = assess_shape([_line("T2-B1", tutorial_no="2")])
    tutorials = [
        _tut("1", tier="introductory",
             textbooks=(_book(original_title="Real Analysis",
                              authors=(("Elias M. Stein", "author"),)),),
             exercise=_book(title="实分析习题集", original_title="Problems in Real Analysis",
                            authors=(("Shakarchi", "author"),))),
        _tut("2", textbooks=(_book(original_title="Real Analysis",
                                   authors=(("Elias M. Stein", "author"),)),)),
    ]
    nudge = nudge_from(assessment, tutorials)
    assert nudge["missing_tiers"] == ["introductory"]
    assert nudge["missing_roles"] == ["exercises"]
    assert nudge["avoid"] == ["Real Analysis", "Stein", "Problems in Real Analysis", "Shakarchi"]


def test_hit_keeps_structured_authors_and_edition() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Elias M. Stein",), edition="2nd ed.")
    result = _result(
        [_tut(textbooks=(_book(authors=(("Elias M. Stein", "author"), ("张三", "translator"))),))],
        [("open_library", StubProvider("open_library", (row,)))],
    )
    line = result.lines[0]
    assert line.author_entries == (
        {"name": "Elias M. Stein", "role": "author"},
        {"name": "张三", "role": "translator"},
    )
    assert line.edition == "2nd ed."


def test_pool_view_is_the_only_face_the_assembler_sees() -> None:
    row = _cand("open_library", "OL:1", "Real Analysis", ("Elias M. Stein",),
                description="长介绍" * 200)
    result = _result([_tut()], [("open_library", StubProvider("open_library", (row,)))])
    view = pool_view(result.lines)[0]
    assert view["line_id"] == "T1-B1"
    assert view["tutorial_no"] == "1" and view["side"] == "textbook" and view["part"] == "全本"
    assert view["provider_id"] == "OL:1"
    assert view["page_url"].startswith("https://") and view["tier"] == "comprehensive"
    assert view["authors"][0]["role"] == "author"
    assert len(view["description"]) <= 160
    assert "why" not in view and "availability" not in view
