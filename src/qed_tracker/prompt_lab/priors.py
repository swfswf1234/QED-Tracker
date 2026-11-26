"""领域先验知识注册表（QED-043 P13 裁决）：领域专属探索引导的唯一集中处（用户审核入口）。

- 域名匹配 = 精确命中优先，未中再走 DOMAIN_PRIOR_ALIASES 别名归一（去首尾空白）；
  未命中返回空 dict，不影响其它领域的学科中立探索；
- 内容允许且仅允许存放领域专属知识（教材偏好/主线提示/命名惯例等）；
  通用模板（templates.py）保持学科中立，由守护测试强制；
- 后续课程侧管线（tree/tutorials）直接复用同一份先验。

修改先验 = 改此文件（git 保留历史），无需版本号。
"""

from __future__ import annotations

DOMAIN_PRIORS: dict[str, dict[str, str]] = {
    "高等数学": {
        "textbook_preference": (
            "美版经典教材内容更详细系统；优先选择已有中文翻译版的美版经典教材；"
            "宁缺勿滥，必须是历经教学检验的经典（如 Rudin、Zorich 级别），不选讲义式或应试类图书"
        ),
        "tracks_hint": (
            "通行划分为三条主线方向（kind=main）：分析学、代数学、概率论与数理统计；"
            "几何与拓扑为重要方向（kind=branch）；方向名以研究生阶段的学科划分与研究领域为准；"
            "课程按知识归属归入相应主线"
        ),
        "naming_convention": (
            "以国内数学系课程命名为准：数学分析（微积分为其工科普称/别名）、"
            "高等代数（线性代数为其别名）、概率论与数理统计；"
            "领域名「数学（高等数学）」与「高等数学」均为正式名称（同指本领域），"
            "「数学」为未登记裸名，不得作为规范名"
        ),
        "anchor_courses": "数学分析、高等代数、概率论与数理统计为三门基石课，必须入选",
        "level_default": "本科-硕士",
        "capstone_hint": "硕士顶峰以研究生资格考试（QE）冲刺为目标组织核心课程",
    },
    "计算机科学与技术": {
        "textbook_preference": (
            "美版经典教材内容更详细系统；优先选择已有中文翻译版的美版经典教材；"
            "宁缺勿滥，必须是历经教学检验的经典（如 K&R、CLRS 级别），不选讲义式或应试类图书"
        ),
        "tracks_hint": (
            "方向划分参照研究型大学的研究生学科设置（如 MIT EECS 的研究领域）："
            "主线方向（kind=main）为理论计算机科学、计算机系统；"
            "重要方向（kind=branch）为人工智能与机器学习、软件工程、编程语言、信息安全、"
            "计算机图形学与计算机视觉；一个方向名只指一个方向，不把两个领域并成一个名字"
        ),
        "naming_convention": (
            "领域名「计算机科学」为通行正式名称（用户裁定采用此称呼），"
            "「计算机科学与技术」为国内学科目录全称（同指本领域）；"
            "课程名以 MIT 等国际通行课程名称作为参考基准（如 6.1000 Introduction to Programming）；"
            "教材偏好以美版经典教材为准"
        ),
        "anchor_courses": "程序设计基础、数据结构与算法为第一门基石课，必须入选",
        "level_default": "本科-硕士",
        "capstone_hint": "前沿以「大语言模型/生成式 AI」方向为顶峰组织课程",
    },
}

PRIOR_KEYS_BY_STEP: dict[str, tuple[str, ...]] = {
    # 探索管线各步注入的先验键集（分步裁剪，2026-08-26 用户裁决；2026-09-03 v8 起领域管线
    # 仅 domain/courses 两步，原 path 步并入 courses，path 键集退役）：
    # domain 步只喂命名/主线/基石/层级四键；courses 步全量；
    # tutorials（课程教材探索，2026-08-26 单 prompt 重设计）仅教材偏好。
    "domain": ("naming_convention", "tracks_hint", "anchor_courses", "level_default"),
    "courses": (
        "naming_convention", "tracks_hint", "anchor_courses", "level_default",
        "textbook_preference", "capstone_hint",
    ),
    "tutorials": ("textbook_preference",),
    # nominations（QED-084 五步链第① 步：书目提名）与 tutorials 同键集——只依赖教材偏好，
    # 书名/作者的存在性由确定性核验面证明，不靠先验。
    "nominations": ("textbook_preference",),
}


DOMAIN_PRIOR_ALIASES: dict[str, tuple[str, ...]] = {
    "高等数学": ("数学（高等数学）",),
    "计算机科学与技术": ("计算机科学",),
}
"""合法别名：同一领域的其它正式写法（2026-10-26 用户裁决：括号限定名与简称同指一个领域）。
「数学」「计算机」等裸名未登记，不在此表——名称门禁按未登记处理（2026-10-27 用户裁定）。"""


def legal_names(domain_name: str) -> set[str]:
    """本领域的正式名 + 已登记别名；未登记领域返回空集（名称门禁据此判 suggested_name 是否越界）。"""
    key = resolve_prior_key(domain_name)
    if not key:
        return set()
    return {key, *DOMAIN_PRIOR_ALIASES.get(key, ())}


def resolve_prior_key(domain_name: str) -> str:
    """领域名 → 先验键：先精确命中，再按别名表归一；都未命中返回空串。"""
    name = (domain_name or "").strip()
    if name in DOMAIN_PRIORS:
        return name
    for canonical, aliases in DOMAIN_PRIOR_ALIASES.items():
        if name in aliases:
            return canonical
    return ""


def get_prior(domain_name: str) -> dict[str, str]:
    """按域名取先验知识（精确匹配 + 别名归一，去首尾空白）；未命中返回空 dict。"""
    return dict(DOMAIN_PRIORS.get(resolve_prior_key(domain_name), {}))


def get_prior_for_step(domain_name: str, step: str) -> dict[str, str]:
    """按步裁剪先验知识：只返回 PRIOR_KEYS_BY_STEP[step] 中声明的键；未命中领域返回空 dict。"""
    allowed = PRIOR_KEYS_BY_STEP.get(step, ())
    prior = DOMAIN_PRIORS.get(resolve_prior_key(domain_name), {})
    return {key: prior[key] for key in allowed if key in prior}
