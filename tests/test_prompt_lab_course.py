"""prompt_lab 课程采选链（course-explore 五步链：提名 → 核验 → 三问 → 补提名 → 整理）。

守护面：
- 注册表：course-explore/nominations@v4 + course-explore/tutorials@v5，模板学科中立；
- 提名步校验：教程数窗口（2~6）、教程号唯一、tier 三档（与三问同口径）、教材 1~3 册、
  习题侧可选（习题册/题解册同槽）、书名+作者+语言硬段、补提名的缺口与 avoid 只在该轮下发；
- 整理步校验：只认核验池 line_id（池外即假书，整条拒绝）、槽位角色匹配、同一套教材必须
  同属一个教程、习题侧必须与教材同教程、套内不重复但跨套放行、书目与 basis 由代码回填、
  name 由代码拼装、套形状硬门（主教材必齐 introductory + comprehensive）、intro 100~200 字、
  set_no 唯一且纯数字；
- priors：nominations / tutorials 步键集注入（textbook_preference）；
- CoursePipeline：教程批次抬头编号、两步模板 id 与调用序、补提名轮只补缺口、核验集为空在
  整理步前失败、payload 注入（course.note / book_preference / reference / pool）、坏 JSON
  一次修复、预算耗尽、校验失败、自建核验面才随管线关闭。

固定 fixture（httpx.MockTransport + 注入核验面），零公网。
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from qed_tracker.prompt_lab import templates as templates_mod
from qed_tracker.prompt_lab.pipeline import CoursePipeline, PipelineError
from qed_tracker.prompt_lab.priors import PRIOR_KEYS_BY_STEP, get_prior_for_step
from qed_tracker.prompt_lab.templates import get_template

# ---------------- 注册表 ----------------


def test_registry_contains_course_tutorials_step() -> None:
    steps = {(t["task"], t["step"]): t["id"] for t in templates_mod.list_templates()}
    assert steps[("course-explore", "tutorials")] == "course-explore/tutorials@v5"


def test_templates_stay_domain_neutral() -> None:
    """守护：新增 course-explore 模板文本同样保持学科中立（专属知识走 priors.py）。"""
    source = templates_mod.__file__
    import pathlib

    text = pathlib.Path(source).read_text(encoding="utf-8")
    bound_words = ("数学", "分析学", "代数", "概率", "物理", "量子", "化学", "生物", "计算机", "经济学")
    hits = [w for w in bound_words if w in text]
    assert not hits, f"模板文本含学科绑定词：{hits}"


# ---------------- priors ----------------


def test_priors_tutorials_step_injects_textbook_preference() -> None:
    assert PRIOR_KEYS_BY_STEP["tutorials"] == ("textbook_preference",)
    full = get_prior_for_step("高等数学", "tutorials")
    assert "textbook_preference" in full
    assert get_prior_for_step("不存在的领域", "tutorials") == {}


# ---------------- 教程提名步（QED-084 五步链第① 步） ----------------


def _book(title: str = "数学分析", original_title: str = "Mathematical Analysis",
          authors=(("Apostol", "author"),), language: str = "en",
          part: str = "全本", exercises_included: bool | None = None) -> dict:
    book = {
        "title": title,
        "original_title": original_title,
        "authors": [{"name": name, "role": role} for name, role in authors],
        "language": language,
        "part": part,
    }
    if exercises_included is not None:
        book["exercises_included"] = exercises_included
    return book


def _tut(tutorial_no: str = "1", *, tier: str = "introductory", why: str = "经典入门教材",
         textbooks: tuple[dict, ...] | None = None, exercise: object = None,
         exercise_role: object = None) -> dict:
    return {
        "tutorial_no": tutorial_no,
        "tier": tier,
        "why": why,
        "textbook": list(textbooks if textbooks is not None else (_book(),)),
        "exercise": exercise,
        "exercise_role": exercise_role,
    }


def _tuts(count: int = 3) -> list[dict]:
    return [_tut(str(i)) for i in range(1, count + 1)]


def _tuts_with(idx: int = 0, count: int = 3, **defect) -> list[dict]:
    """一批合法教程：其余条目合法，只有第 idx 条被改写。"""
    items = _tuts(count)
    tutorial_no = defect.pop("tutorial_no", items[idx]["tutorial_no"])
    items[idx] = _tut(tutorial_no, **defect)
    return items


def test_registry_contains_course_nominations_step() -> None:
    steps = {(t["task"], t["step"]): t["id"] for t in templates_mod.list_templates()}
    assert steps[("course-explore", "nominations")] == "course-explore/nominations@v4"


def test_priors_nominations_step_injects_textbook_preference() -> None:
    assert PRIOR_KEYS_BY_STEP["nominations"] == ("textbook_preference",)
    assert "textbook_preference" in get_prior_for_step("高等数学", "nominations")
    assert get_prior_for_step("不存在的领域", "nominations") == {}


def test_nominations_validator_accepts_well_formed_batch() -> None:
    template = get_template("course-explore", "nominations")
    value = template.validator()({"tutorials": _tuts(3)})
    assert len(value["tutorials"]) == 3
    first = value["tutorials"][0]
    assert first["tutorial_no"] == "1"
    assert first["tier"] == "introductory"
    assert first["textbook"][0]["title"] == "数学分析"
    assert first["textbook"][0]["original_title"] == "Mathematical Analysis"
    assert first["textbook"][0]["authors"] == [{"name": "Apostol", "role": "author"}]
    assert first["textbook"][0]["part"] == "全本"
    assert first["exercise"] is None


def test_nominations_validator_accepts_exercise_side() -> None:
    template = get_template("course-explore", "nominations")
    items = _tuts(2)
    items[0] = _tut("1", exercise=_book(title="习题集", original_title="Problems"), exercise_role="exercises")
    items[1] = _tut("2", exercise=_book(title="题解", original_title="Solutions"), exercise_role="solutions")
    value = template.validator()({"tutorials": items})
    assert value["tutorials"][0]["exercise"]["title"] == "习题集"
    assert value["tutorials"][0]["exercise_role"] == "exercises"
    assert value["tutorials"][1]["exercise_role"] == "solutions"


def test_nominations_validator_nudge_round_allows_single_tutorial() -> None:
    """补提名轮只补缺口：1 套即可（9B 实测只补 1 套，硬卡 2 套会判死正确回答）。"""
    template = get_template("course-explore", "nominations")
    nudge = {"missing_tiers": ["introductory"], "missing_roles": ["exercises"], "avoid": []}
    value = template.validator({"nudge": nudge})({"tutorials": _tuts(1)})
    assert len(value["tutorials"]) == 1
    with pytest.raises(ValueError, match="1~6"):
        template.validator({"nudge": nudge})({"tutorials": _tuts(7)})


def test_nominations_validator_allows_authorless_exercise_only() -> None:
    """习题侧 authors 可为空（核验按「作者缺失」入账）；教材侧仍必须署名。"""
    template = get_template("course-explore", "nominations")
    value = template.validator()(
        {"tutorials": _tuts_with(exercise=_book(authors=()), exercise_role="solutions")}
    )
    assert value["tutorials"][0]["exercise"]["authors"] == []
    with pytest.raises(ValueError, match="authors"):
        template.validator()({"tutorials": _tuts_with(textbooks=(_book(authors=()),))})


def test_nominations_validator_accepts_self_contained_textbook() -> None:
    """教材即「教材 + 习题集」合体：exercises_included 是书籍属性声明，不占第二条书目槽。"""
    template = get_template("course-explore", "nominations")
    value = template.validator()({"tutorials": _tuts_with(
        textbooks=(_book(exercises_included=True),), exercise=None)})
    assert value["tutorials"][0]["textbook"][0]["exercises_included"] is True
    assert value["tutorials"][0]["exercise"] is None
    with pytest.raises(ValueError, match="exercises_included"):
        template.validator()({"tutorials": _tuts_with(
            textbooks=(_book(exercises_included="是"),), exercise=None)})  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"tutorials": _tuts(1)}, "2~6"),
        ({"tutorials": _tuts(7)}, "2~6"),
        ({"tutorials": []}, "2~6"),
        ({"tutorials": _tuts_with(idx=1, tutorial_no="1")}, "重复"),
        ({"tutorials": _tuts_with(tutorial_no="01a")}, "tutorial_no"),
        ({"tutorials": _tuts_with(tutorial_no="123")}, "tutorial_no"),
        ({"tutorials": _tuts_with(tier="core")}, "tier"),
        ({"tutorials": _tuts_with(why="")}, "why"),
        ({"tutorials": _tuts_with(why="长" * 81)}, "why"),
        ({"tutorials": _tuts_with(textbooks=())}, "textbook"),
        ({"tutorials": _tuts_with(textbooks=(_book(),) * 4)}, "textbook"),
        ({"tutorials": _tuts_with(textbooks=("不是对象",))}, "必须是对象"),
        ({"tutorials": _tuts_with(textbooks=(_book(authors=()),))}, "authors"),
        ({"tutorials": _tuts_with(textbooks=(_book(authors=(("X", "editor"),)),))}, "role"),
        ({"tutorials": _tuts_with(textbooks=(_book(original_title=""),))}, "original_title"),
        ({"tutorials": _tuts_with(textbooks=(_book(title=""),))}, "title"),
        ({"tutorials": _tuts_with(textbooks=(_book(language="fr"),))}, "language"),
        ({"tutorials": _tuts_with(textbooks=(_book(part="别册"),))}, "part"),
        ({"tutorials": _tuts_with(exercise="不是对象")}, "必须是对象"),
        ({"tutorials": _tuts_with(exercise=_book(), exercise_role="reader")}, "exercise_role"),
        ({"tutorials": _tuts(3) + ["不是对象"]}, "tutorials\\[3\\]"),
        ({"oops": 1}, "tutorials"),
    ],
)
def test_nominations_validator_rejects(payload: dict, message: str) -> None:
    template = get_template("course-explore", "nominations")
    with pytest.raises(ValueError, match=message):
        template.validator()(payload)


def test_nominations_user_text_carries_nudge_only_when_given() -> None:
    template = get_template("course-explore", "nominations")
    course = {"name": "数学分析", "note": "本科第一门分析课"}
    base = {"course": course, "book_preference": {}, "reference": "", "nudge": {}}
    plain = template.build_user(base)
    assert "本轮为补提名" not in plain
    assert "优选 2~6" in plain
    assert "原著语种" in plain
    assert "introductory" in plain and "comprehensive" in plain  # 档位值域写在要求里
    assert "tutorials" in plain  # 输出格式为教程数组
    nudged = template.build_user({
        **base,
        "nudge": {"missing_tiers": ["introductory"], "missing_roles": ["exercises"], "avoid": ["Rudin"]},
    })
    assert "本轮为补提名" in nudged
    assert "补提名 1~6" in nudged
    assert "introductory" in nudged and "exercises" in nudged and "Rudin" in nudged


# ---------------- 整理步校验（tutorials@v5：只在核验集内取舍 + 教程内配对） ----------------


_DEFAULT_INTRO = ("芝加哥大学分析学泰斗的经典教材，以严格公理化风格著称。"
                  "从实数系构造到多元分析一气呵成，论述精炼优美，视野高屋建瓴。"
                  "适合数学系高年级本科生和研究生深度学习，是分析方向的必备参考。"
                  "配套习题难度极高，建议配合提示集使用。")  # ~130字

_MISSING = object()


def _pool_row(line_id: str = "T1-B1", *, tutorial_no: str = "1", side: str = "textbook",
              title: str = "数学分析原理",
              original_title: str = "Principles of Mathematical Analysis",
              authors=(("Rudin", "author"),), roles=("textbook",), tier: str = "comprehensive",
              language: str = "en", part: str = "全本", publisher: str = "Springer",
              edition: str = "第3版", year: str = "1976", **overrides) -> dict:
    """核验池一行（与 `pool_view` 同形）：整理步的唯一可选项。"""
    base = {
        "line_id": line_id,
        "tutorial_no": tutorial_no,
        "side": side,
        "title": title,
        "original_title": original_title,
        "authors": [{"name": name, "role": role} for name, role in authors],
        "roles": list(roles),
        "tier": tier,
        "part": part,
        "language": language,
        "verified_title": original_title,
        "verified_language": language,
        "publisher": publisher,
        "edition": edition,
        "year": year,
        "provider": "open_library",
        "provider_id": f"OL:{line_id}",
        "page_url": f"https://openlibrary.org/works/{line_id}",
        "description": "Classic text.",
    }
    base.update(overrides)
    return base


def _pool(*rows: dict) -> list[dict]:
    return list(rows) or [
        _pool_row("T1-B1", tutorial_no="1", tier="introductory", title="微积分",
                  original_title="Calculus"),
        _pool_row("T2-B1", tutorial_no="2", tier="comprehensive"),
        _pool_row("T1-E", tutorial_no="1", side="exercise", roles=("exercises",),
                  tier="introductory", title="习题集", original_title="Problems"),
        _pool_row("T2-E", tutorial_no="2", side="exercise", roles=("solutions",),
                  tier="comprehensive", title="题解", original_title="Solutions"),
    ]


def _cite(*line_ids: str) -> list[dict]:
    return [{"line_id": line_id} for line_id in line_ids]


def _set(set_no: str = "1", *, position: str = "beginner", intro: str = "",
         textbook_ref: list[dict] | None = None, exercise_ref: object = _MISSING,
         parallel_ref: object = None) -> dict:
    return {
        "set_no": set_no,
        "position": position,
        "intro": intro or _DEFAULT_INTRO,
        "textbook_ref": textbook_ref if textbook_ref is not None else _cite(f"T{set_no}-B1"),
        "exercise_ref": _cite(f"T{set_no}-E") if exercise_ref is _MISSING else exercise_ref,
        "parallel_ref": parallel_ref,
    }


def _v5(value: dict, pool: list[dict]) -> dict:
    template = get_template("course-explore", "tutorials")
    return template.validator({"pool": pool})(value)


def test_tutorials_backfills_refs_and_basis_from_pool() -> None:
    """模型只交 line_id：书目字段与 basis 由代码回填，name 也由代码拼装。"""
    result = _v5({"tutorials": [_set("1", textbook_ref=_cite("T1-B1")),
                                _set("2", position="comprehensive",
                                     textbook_ref=_cite("T2-B1"), exercise_ref=None)]}, _pool())
    lead = result["tutorials"][0]["textbook_ref"][0]
    assert lead["title"] == "微积分"
    assert lead["part"] == "全本"
    assert lead["authors"] == [{"name": "Rudin", "role": "author"}]
    assert lead["publisher"] == "Springer" and lead["edition"] == "第3版"
    assert lead["year"] == 1976 and lead["language"] == "en"
    assert lead["roles"] == ["textbook"]
    assert lead["basis"] == {
        "provider": "open_library", "provider_id": "OL:T1-B1",
        "url": "https://openlibrary.org/works/T1-B1",
        "verified_title": "Calculus", "verified_language": "en",
    }
    assert result["tutorials"][0]["name"] == "教程1：Rudin《微积分》"


def test_tutorials_year_non_numeric_backfills_null() -> None:
    pool = _pool(_pool_row("T1-B1", tier="introductory", title="微积分", original_title="Calculus",
                           year=""),
                 _pool_row("T2-B1", year="2005"),
                 _pool_row("T1-E", side="exercise", roles=("exercises",), tier="introductory",
                           original_title="Problems"),
                 _pool_row("T2-E", side="exercise", roles=("solutions",), tier="comprehensive",
                           original_title="Solutions"))
    result = _v5({"tutorials": [_set("1", textbook_ref=_cite("T1-B1")),
                                _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=None)]}, pool)
    assert result["tutorials"][0]["textbook_ref"][0]["year"] is None
    assert result["tutorials"][1]["textbook_ref"][0]["year"] == 2005


def test_tutorials_rejects_line_id_outside_pool() -> None:
    """假书的暴露点：核验集里没有的 id 整条拒绝。"""
    with pytest.raises(ValueError, match="不在核验集内"):
        _v5({"tutorials": [_set("1", textbook_ref=_cite("T9-B1")),
                           _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=None)]}, _pool())


def test_tutorials_slot_roles_must_match_verified_book() -> None:
    """textbook_ref 只能指教材行；exercise_ref 可接习题册或题解册（同槽承接）。"""
    with pytest.raises(ValueError, match="角色"):
        _v5({"tutorials": [_set("1", textbook_ref=_cite("T1-E")),
                           _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=None)]}, _pool())
    ok = _v5({"tutorials": [
        _set("1", textbook_ref=_cite("T1-B1"), exercise_ref=_cite("T1-E")),
        _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=_cite("T2-E")),
    ]}, _pool())
    assert ok["tutorials"][0]["exercise_ref"][0]["roles"] == ["exercises"]
    assert ok["tutorials"][1]["exercise_ref"][0]["roles"] == ["solutions"]


def test_tutorials_textbook_volumes_must_share_one_tutorial() -> None:
    """同一套的多册教材必须同属一个教程（T 前缀相同），否则成套方案就是跨教程拼凑。"""
    with pytest.raises(ValueError, match="同属一个教程"):
        _v5({"tutorials": [
            _set("1", textbook_ref=_cite("T1-B1", "T2-B1"), exercise_ref=None),
            _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=None),
        ]}, _pool())


def test_tutorials_exercise_must_pair_with_same_tutorial() -> None:
    """习题侧必须与主教材同属一个教程；跨教程借习题册不算一一对应。"""
    with pytest.raises(ValueError, match="不同属一个教程"):
        _v5({"tutorials": [
            _set("1", textbook_ref=_cite("T1-B1"), exercise_ref=_cite("T2-E")),
            _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=_cite("T2-E")),
        ]}, _pool())


def test_tutorials_tier_hard_gate_needs_intro_and_comprehensive() -> None:
    """套形状硬门（O-6）：两套主教材全是 comprehensive 即打回。"""
    pool = _pool(_pool_row("T1-B1", tier="comprehensive"), _pool_row("T2-B1"),
                 _pool_row("T1-E", side="exercise", roles=("exercises",), tier="comprehensive"),
                 _pool_row("T2-E", side="exercise", roles=("solutions",), tier="comprehensive"))
    with pytest.raises(ValueError, match="套形状硬门"):
        _v5({"tutorials": [_set("1", textbook_ref=_cite("T1-B1")),
                           _set("2", textbook_ref=_cite("T2-B1"))]}, pool)


def test_tutorials_rejects_duplicate_line_within_set_but_allows_across_sets() -> None:
    with pytest.raises(ValueError, match="在本套内重复引用"):
        _v5({"tutorials": [_set("1", textbook_ref=_cite("T1-B1", "T1-B1"), exercise_ref=None),
                           _set("2", textbook_ref=_cite("T2-B1"), exercise_ref=None)]}, _pool())
    ok = _v5({"tutorials": [
        _set("1", textbook_ref=_cite("T1-B1"), exercise_ref=None),
        _set("2", position="comprehensive", textbook_ref=_cite("T2-B1"), exercise_ref=None),
    ]}, _pool())
    assert [item["textbook_ref"][0]["title"] for item in ok["tutorials"]] == ["微积分", "数学分析原理"]


def test_tutorials_requires_tutorials_array() -> None:
    with pytest.raises(ValueError, match="tutorials 缺失"):
        _v5({"oops": 1}, _pool())


@pytest.mark.parametrize(
    ("tutorials", "message"),
    [
        ([], "2~4"),
        ([_set(str(i)) for i in range(1, 6)], "2~4"),
        ([_set("1"), _set("1")], "set_no 重复"),
        ([_set("123"), _set("2")], "set_no"),
        ([_set("A"), _set("2")], "set_no"),
        ([_set("1", position="deep"), _set("2")], "position"),
        ([_set("1", intro="太短"), _set("2")], "intro"),
        ([_set("1", intro="长" * 300), _set("2")], "intro"),
        ([_set("1", textbook_ref=[]), _set("2")], "textbook_ref"),
    ],
)
def test_tutorials_shape_rejects(tutorials: list[dict], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _v5({"tutorials": tutorials}, _pool())


def test_tutorials_user_text_offers_pool_and_forbids_restating_bibliography() -> None:
    template = get_template("course-explore", "tutorials")
    user_text = template.build_user({
        "course": {"name": "数学分析", "note": "严格分析第一课"},
        "book_preference": {"textbook_preference": "偏好美版经典"},
        "reference": {"mode": "direct", "text": "", "truncated": False},
        "pool": _pool(),
    })
    assert "line_id" in user_text and '"line_id":"T1-B1"' in user_text
    assert "核验集" in user_text and "不可信" in template.system
    assert "beginner" in user_text and "comprehensive" in user_text  # position 五档
    assert "tier=introductory" in user_text  # 硬门写在要求里
    assert "同属一个教程" in user_text  # 配对约束
    assert "Classic text." in user_text  # 官方介绍随池下发


def test_tutorials_hard_tiers_match_pool_assessment() -> None:
    """守护：整理步硬门与三问判定同一口径（两处常量漂移即红）。"""
    from qed_tracker.application import tutorial_pool

    assert templates_mod._TIER_GATE == tutorial_pool._HARD_TIERS
    assert templates_mod._NOMINATION_TIERS == tutorial_pool._TIERS


# ---------------- 管线 fixtures（五步链） ----------------


class _EchoFace:
    """按「原名 姓氏」检索词造一条命中：让每条提名都证真，专测编排而非匹配。"""

    def __init__(self) -> None:
        self.queries: list[str] = []

    def search(self, query: str, limit: int = 10) -> list:
        from qed_tracker.models import Availability, Candidate

        self.queries.append(query)
        head, _, tail = query.rpartition(" ")
        title, surname = (head, tail) if tail else (query, "")
        return [Candidate(
            provider="echo", provider_id=f"echo:{query}", title=title, authors=(surname,),
            language="eng", year="2000", publisher="Echo Press",
            page_url=f"https://example.org/{title}", availability=Availability.METADATA_ONLY,
            description="Echo blurb.",
        )][:limit]

    def close(self) -> None:
        pass


class _NoHit:
    """核验面一条不中（假书或站点不可达的形状）。"""

    def search(self, query: str, limit: int = 10) -> list:
        return []

    def close(self) -> None:
        pass


_COURSE = {
    "course_id": "mathematical_analysis",
    "name": "数学分析",
    "aliases": ["数学分析（高等数学）"],
    "stage": "本科基础",
    "prerequisites": ["point_set_topology"],
    "note": "数学系的第一门严格分析课。以 ε-δ 极限语言重建微积分。",
}

# (教材原名, 教材姓氏, tier, 习题侧 (原名, 姓氏, role) 或 None)
_NOM_SPECS = (
    ("Analysis", "Apostol", "introductory", ("Problems", "Sakaguchi", "exercises")),
    ("RealAnalysis", "Stein", "comprehensive", None),
    ("Supplement", "Polya", "supplement", ("Solutions", "Zorich", "solutions")),
    ("Lectures", "Tao", "supplement", None),
    ("WorkedExamples", "Halmos", "supplement", None),
    ("ProblemNotes", "Spivak", "supplement", None),
)


def _round_tuts(offset: int = 0, keep: tuple[int, ...] = (0, 1, 2)) -> list[dict]:
    """一批合法教程提名（tutorial_no 可整体偏移，供补提名轮复用）。"""
    items: list[dict] = []
    for index in keep:
        original, surname, tier, exercise = _NOM_SPECS[index]
        item: dict[str, Any] = {
            "tutorial_no": str(index + 1 + offset),
            "tier": tier,
            "why": "经典教材",
            "textbook": [{"title": original, "original_title": original,
                          "authors": [{"name": surname, "role": "author"}],
                          "language": "en", "part": "全本"}],
            "exercise": None,
            "exercise_role": None,
        }
        if exercise is not None:
            ex_title, ex_surname, ex_role = exercise
            item["exercise"] = {"title": ex_title, "original_title": ex_title,
                                "authors": [{"name": ex_surname, "role": "author"}],
                                "language": "en", "part": "全本"}
            item["exercise_role"] = ex_role
        items.append(item)
    return items


def _round_tuts_json(offset: int = 0, keep: tuple[int, ...] = (0, 1, 2)) -> str:
    return json.dumps({"tutorials": _round_tuts(offset, keep)})


_TUTORIALS_RESP = {"tutorials": [
    {"set_no": "1", "position": "beginner", "intro": _DEFAULT_INTRO,
     "textbook_ref": [{"line_id": "T1-B1"}], "exercise_ref": [{"line_id": "T1-E"}],
     "parallel_ref": None},
    {"set_no": "2", "position": "comprehensive", "intro": _DEFAULT_INTRO,
     "textbook_ref": [{"line_id": "T2-B1"}], "exercise_ref": None, "parallel_ref": None},
]}


def _pipeline(responses: list[str], *, providers: Any = None, **overrides) -> CoursePipeline:
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": queue.pop(0)}, "finish_reason": "stop"}],
                  "usage": {"total_tokens": 10}},
            request=request,
        )

    defaults: dict[str, Any] = dict(api_key="k", call_budget=9)
    defaults.update(overrides)
    pipeline = CoursePipeline(client=httpx.Client(transport=httpx.MockTransport(handler)), **defaults)
    pipeline._pool_providers = providers if providers is not None else [("echo", _EchoFace())]
    return pipeline


# ---------------- 管线行为（五步链） ----------------


def test_course_pipeline_runs_nomination_then_assembly() -> None:
    pipeline = _pipeline([_round_tuts_json(), json.dumps(_TUTORIALS_RESP)])
    report = pipeline.explore(_COURSE, mode="direct")
    assert [c["step"] for c in pipeline.step_calls] == ["nominations", "tutorials"]
    assert [c["template_id"] for c in pipeline.step_calls] == [
        "course-explore/nominations@v4", "course-explore/tutorials@v5",
    ]
    assert pipeline.calls == 2
    assert len(report["tutorials"]) == 2
    assert report["tutorials"][0]["proposal_id"].startswith("pp_")
    assert report["tutorials"][0]["textbook_ref"][0]["basis"]["provider"] == "echo"
    evidence = report["evidence"]
    assert evidence["nominated_tutorials"] == 3 and evidence["nominated_books"] == 5
    assert evidence["rounds"] == 1
    assert evidence["shape"] == {"sufficient": True, "missing_tiers": [], "missing_roles": [],
                                 "soft_gaps": []}
    assert {row["line_id"] for row in evidence["verified"]} == {
        "T1-B1", "T1-E", "T2-B1", "T3-B1", "T3-E",
    }
    assert evidence["missing"] == [] and evidence["provider_calls"]


def test_course_pipeline_second_round_nudges_only_gaps() -> None:
    """② 三问不足 → ③ 带缺口补提名 → 再核验；只两轮，不多打。"""
    captured: list[dict] = []
    assembly = {"tutorials": [
        {"set_no": "1", "position": "beginner", "intro": _DEFAULT_INTRO,
         "textbook_ref": [{"line_id": "T5-B1"}], "exercise_ref": [{"line_id": "T5-E"}],
         "parallel_ref": None},
        {"set_no": "2", "position": "comprehensive", "intro": _DEFAULT_INTRO,
         "textbook_ref": [{"line_id": "T1-B1"}], "exercise_ref": None, "parallel_ref": None},
    ]}
    queue = [_round_tuts_json(keep=(1, 3, 4, 5)), _round_tuts_json(offset=10, keep=(0, 2)),
             json.dumps(assembly)]

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": queue.pop(0)},
                                                      "finish_reason": "stop"}],
                                         "usage": {"total_tokens": 10}}, request=request)

    pipeline = CoursePipeline(client=httpx.Client(transport=httpx.MockTransport(handler)),
                              api_key="k", call_budget=9)
    pipeline._pool_providers = [("echo", _EchoFace())]
    report = pipeline.explore(_COURSE, mode="direct")
    assert [c["step"] for c in pipeline.step_calls] == ["nominations", "nominations", "tutorials"]
    assert report["evidence"]["rounds"] == 2
    assert report["evidence"]["nominated_tutorials"] == 6
    assert report["evidence"]["nominated_books"] == 8
    second_user = captured[1]["messages"][1]["content"]
    assert "本轮为补提名" in second_user
    assert "comprehensive" in second_user and "exercises" in second_user
    assert "Analysis" in second_user  # avoid 里带上轮已提名过的原名


def test_course_pipeline_empty_pool_raises_before_assembly() -> None:
    """核验集为空（假书／核验面不可达）：不浪费整理步的调用。"""
    pipeline = _pipeline([_round_tuts_json(), _round_tuts_json(offset=10)],
                         providers=[("none", _NoHit())])
    with pytest.raises(PipelineError, match="核验集为空"):
        pipeline.explore(_COURSE, mode="direct")
    assert [c["step"] for c in pipeline.step_calls] == ["nominations", "nominations"]


def test_course_pipeline_payload_carries_note_prior_and_reference() -> None:
    captured: list[dict] = []
    queue = [_round_tuts_json(), json.dumps(_TUTORIALS_RESP)]

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": queue.pop(0)},
                                                      "finish_reason": "stop"}],
                                         "usage": {"total_tokens": 10}}, request=request)

    pipeline = CoursePipeline(client=httpx.Client(transport=httpx.MockTransport(handler)),
                              api_key="k", call_budget=9)
    pipeline._pool_providers = [("echo", _EchoFace())]
    pipeline.explore(_COURSE, domain_name="高等数学", mode="text",
                     ref_text="用户偏好：需要习题讲解视频配套。")
    nomination_text = captured[0]["messages"][1]["content"]
    assembly_text = captured[1]["messages"][1]["content"]
    assert "数学系的第一门严格分析课" in nomination_text  # course.note 注入
    assert "textbook_preference" in nomination_text  # priors 注入
    assert '"mode": "text"' in nomination_text and "习题讲解视频" in nomination_text
    assert "Analysis" in assembly_text  # 核验集随整理步下发
    assert "textbook_preference" in assembly_text


def test_course_pipeline_repairs_bad_json_once() -> None:
    pipeline = _pipeline(["not-json", _round_tuts_json(), json.dumps(_TUTORIALS_RESP)])
    report = pipeline.explore(_COURSE, mode="direct")
    assert len(report["tutorials"]) == 2
    assert pipeline.calls == 3


def test_course_pipeline_wraps_validate_failure() -> None:
    """整理步引用了池外 id：修复重试仍不改 → 整步失败，绝不静默丢套。"""
    bad = {"tutorials": [
        {"set_no": "1", "position": "beginner", "intro": _DEFAULT_INTRO,
         "textbook_ref": [{"line_id": "T99-B1"}], "exercise_ref": None, "parallel_ref": None},
        {"set_no": "2", "position": "comprehensive", "intro": _DEFAULT_INTRO,
         "textbook_ref": [{"line_id": "T2-B1"}], "exercise_ref": None, "parallel_ref": None},
    ]}
    pipeline = _pipeline([_round_tuts_json(), json.dumps(bad), json.dumps(bad)])
    with pytest.raises(PipelineError, match="tutorials"):
        pipeline.explore(_COURSE, mode="direct")


def test_course_pipeline_budget_exhaustion_raises() -> None:
    """预算耗尽：坏 JSON 触发修复重试时二次调用超出预算 → PipelineError。"""
    pipeline = _pipeline(["not-json"], call_budget=1)
    with pytest.raises(PipelineError):
        pipeline.explore(_COURSE, mode="direct")


def test_course_pipeline_closes_owned_providers_only() -> None:
    """自建的核验面随管线关闭；注入的 provider 归调用方管。"""
    closed: list[str] = []

    class _CountingFace(_NoHit):
        def close(self) -> None:
            closed.append("closed")

    pipeline = _pipeline([])
    pipeline._pool_providers = [("injected", _CountingFace())]
    pipeline.close()
    assert closed == []
    pipeline._pool_providers = None
    pipeline._owned_providers = [("owned", _CountingFace())]
    pipeline.close()
    assert closed == ["closed"]
