from __future__ import annotations

from typing import Any, Dict, List, Literal, Tuple


def assessment_questions() -> List[Dict[str, Any]]:
    """
    12 questions (0-3): college scenes. Frontend should render from this.
    """
    return [
        {"key": "q1", "dim": "anxiety", "text": "临近考试/考核时，我会明显紧张或担心"},
        {"key": "q2", "dim": "anxiety", "text": "我会反复想着“万一出错/考不好怎么办”"},
        {"key": "q3", "dim": "anxiety", "text": "我会出现心慌、坐立不安或胸口发紧"},
        {"key": "q4", "dim": "stress", "text": "我觉得作业/论文/DDL 让我喘不过气"},
        {"key": "q5", "dim": "stress", "text": "我常觉得“怎么都做不完”，很难停下来休息"},
        {"key": "q6", "dim": "stress", "text": "我会因为压力变得更容易烦躁或敏感"},
        {"key": "q7", "dim": "mood", "text": "我感到疲惫、提不起精神"},
        {"key": "q8", "dim": "mood", "text": "我对很多事兴趣下降或开心不起来"},
        {"key": "q9", "dim": "mood", "text": "我更常自责或否定自己"},
        {"key": "q10", "dim": "social", "text": "我会回避社交/不想与人相处，觉得很耗"},
        {"key": "q11", "dim": "sleep", "text": "我睡眠受影响（难入睡/易醒/多梦）"},
        {"key": "q12", "dim": "self", "text": "我常觉得自己不够好，缺少被肯定的感觉"},
    ]


def answer_options() -> List[Dict[str, Any]]:
    return [
        {"value": 0, "label": "0 从不"},
        {"value": 1, "label": "1 偶尔"},
        {"value": 2, "label": "2 经常"},
        {"value": 3, "label": "3 几乎总是"},
    ]


def _clamp(v: Any) -> int:
    try:
        x = int(v)
    except Exception:
        return 0
    return max(0, min(3, x))


def score(answers: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns structured report for assessment -> insight -> intervention.
    """
    dims = {"anxiety": 0, "stress": 0, "mood": 0, "social": 0, "sleep": 0, "self": 0}
    qmap = {q["key"]: q["dim"] for q in assessment_questions()}
    for k, v in (answers or {}).items():
        dim = qmap.get(k)
        if dim:
            dims[dim] += _clamp(v)

    total = sum(dims.values())

    def lv0_9(v: int) -> Literal["low", "mid", "high"]:
        if v >= 7:
            return "high"
        if v >= 4:
            return "mid"
        return "low"

    tag = "well"
    title = "心理状态良好"
    interpretation = "从你的回答来看，你的整体状态比较稳定。即便有波动，也更像是可调节的日常压力反应。"

    if total >= 22 or dims["stress"] >= 8:
        tag, title = "stress_overload", "压力过大"
        interpretation = "你可能正在承受较高的任务负荷与期待，容易出现疲惫、烦躁或被催促感。"
    elif dims["anxiety"] >= 7:
        tag, title = "anxiety_moderate", "中度焦虑倾向"
        interpretation = "你近期的紧张与担心偏多，可能伴随对不确定的敏感、反复思考或身体紧绷。"
    elif dims["anxiety"] >= 4:
        tag, title = "anxiety_mild", "轻度焦虑倾向"
        interpretation = "你可能在某些情境下更容易紧张或担心，这是压力下常见的反应。"
    elif dims["mood"] >= 6 or (dims["mood"] >= 4 and dims["self"] >= 2):
        tag, title = "mood_fluctuation", "轻度情绪波动"
        interpretation = "你可能更容易疲惫、低落或自我否定，情绪需要被温柔照顾与恢复。"
    elif dims["sleep"] >= 2 and (dims["anxiety"] >= 4 or dims["stress"] >= 4):
        tag, title = "sleep_affected", "睡眠受影响"
        interpretation = "你的睡眠可能被压力或担心牵动，先把夜晚安稳下来会很关键。"

    actions: List[str]
    auto_message: str
    if tag == "stress_overload":
        actions = [
            "做一次“减负清单”：分成 必须今天做 / 本周做 / 可以放下。先只抓 1 件必须的。",
            "把任务切到 25 分钟一段：完成一段就允许自己停 5 分钟。",
            "练习自我接纳句式：把“必须完美”换成“先做到足够好”。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "我更想先帮你把负担放回地上。我们不追求一下子解决全部，只找一个“今晚就能做的小一步”。你愿意告诉我：最压你的那件事是什么？"
        )
    elif tag in ("anxiety_moderate", "anxiety_mild"):
        actions = [
            "做 3 轮慢呼吸：吸 4 秒、呼 6 秒，让身体先从警觉里退出来。",
            "把担心写成两列：我在担心什么 / 我能做的最小一步（每次只写 3 条）。",
            "睡前 30 分钟降刺激：屏幕远一点、灯光暗一点、让大脑慢慢收尾。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "我们先不和焦虑硬碰硬，先把身体安稳下来。你现在更像是“心里想太多”，还是“身体很紧绷/心慌”？"
        )
    elif tag == "mood_fluctuation":
        actions = [
            "把照顾自己放回日程：先从“按时吃一顿热饭/洗个热水澡/晒 10 分钟太阳”选 1 个。",
            "把自我否定换成事实句：今天我做到了什么（写 3 条就够）。",
            "找一个安全的人或地点：和朋友聊 10 分钟/去图书馆坐一会儿，让自己不那么孤单。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "你不用强迫自己立刻好起来。我们先让情绪被接住。你愿意告诉我，最近最让你心里发空的是哪件事吗？"
        )
    elif tag == "sleep_affected":
        actions = [
            "固定一个“睡前收尾动作”：写 3 条明天要做的事就停。",
            "做 3 轮慢呼吸（吸 4、呼 6），再把肩颈轻轻放松。",
            "夜里醒来时先不责备自己：告诉自己“我在恢复”，再把注意力放回呼吸。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "今晚我们把目标定得很温柔：先让身体睡得更踏实一点。你是更难入睡，还是容易半夜醒来？"
        )
    else:
        actions = [
            "每天给自己 10 分钟“什么都不证明”的时间：散步/拉伸/静坐都可以。",
            "用一句更温柔的话替换责备：把“我怎么这么差”换成“我已经很努力了，我先稳住”。",
            "睡前把明天要做的事写成 3 条就停，给大脑一个收尾信号。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "我想用更温柔的方式陪你做一个小闭环：此刻对你来说，最需要先被照顾的是睡眠、学业压力，还是人际关系里的那份委屈？"
        )

    overall = {
        "dims": {
            "anxiety": {"score": dims["anxiety"], "level": lv0_9(dims["anxiety"])},
            "stress": {"score": dims["stress"], "level": lv0_9(dims["stress"])},
            "mood": {"score": dims["mood"], "level": lv0_9(dims["mood"])},
            "social": {"score": dims["social"], "level": "mid" if dims["social"] >= 2 else "low"},
            "sleep": {"score": dims["sleep"], "level": "mid" if dims["sleep"] >= 2 else "low"},
            "self": {"score": dims["self"], "level": "mid" if dims["self"] >= 2 else "low"},
        },
        "total": {"score": total, "level": "high" if total >= 22 else ("mid" if total >= 14 else "low")},
    }

    return {
        "tag": tag,
        "title": title,
        "interpretation": interpretation,
        "actions": actions,
        "overall": overall,
        "auto_message": auto_message,
    }

