from __future__ import annotations

from typing import Any, Dict, List, Literal


def assessment_questions() -> List[Dict[str, Any]]:
    """
    标准化筛查题项：
    - GAD-7（q1-q7，焦虑）
    - PHQ 核心 5 题（q8-q12，情绪相关）
    评估时间范围：最近两周。
    """
    return [
        {"key": "q1", "dim": "anxiety", "scale": "GAD-7", "text": "感到紧张、焦虑或心神不定"},
        {"key": "q2", "dim": "anxiety", "scale": "GAD-7", "text": "无法停止或控制担忧"},
        {"key": "q3", "dim": "anxiety", "scale": "GAD-7", "text": "对各种各样的事情担忧过多"},
        {"key": "q4", "dim": "anxiety", "scale": "GAD-7", "text": "很难放松下来"},
        {"key": "q5", "dim": "anxiety", "scale": "GAD-7", "text": "由于不安而无法静坐"},
        {"key": "q6", "dim": "anxiety", "scale": "GAD-7", "text": "变得容易烦恼或急躁"},
        {"key": "q7", "dim": "anxiety", "scale": "GAD-7", "text": "感到好像将有可怕的事情发生"},
        {"key": "q8", "dim": "mood", "scale": "PHQ-core", "text": "做事时提不起劲或没有兴趣"},
        {"key": "q9", "dim": "mood", "scale": "PHQ-core", "text": "感到心情低落、沮丧或绝望"},
        {"key": "q10", "dim": "sleep", "scale": "PHQ-core", "text": "入睡困难、睡不安稳或睡得过多"},
        {"key": "q11", "dim": "mood", "scale": "PHQ-core", "text": "感到疲倦或没有活力"},
        {"key": "q12", "dim": "self", "scale": "PHQ-core", "text": "觉得自己很糟，或觉得自己很失败，让自己或家人失望"},
    ]


def answer_options() -> List[Dict[str, Any]]:
    return [
        {"value": 0, "label": "0 完全没有"},
        {"value": 1, "label": "1 好几天"},
        {"value": 2, "label": "2 一半以上天数"},
        {"value": 3, "label": "3 几乎每天"},
    ]


def _clamp(v: Any) -> int:
    try:
        x = int(v)
    except Exception:
        return 0
    return max(0, min(3, x))


def score(answers: Dict[str, Any]) -> Dict[str, Any]:
    """
    结构化输出，基于标准化分值：
    - GAD-7：0-21
    - PHQ 核心 5 题：0-15
    """
    dims = {"anxiety": 0, "stress": 0, "mood": 0, "social": 0, "sleep": 0, "self": 0}
    qmap = {q["key"]: q["dim"] for q in assessment_questions()}
    for k, v in (answers or {}).items():
        dim = qmap.get(k)
        if dim:
            dims[dim] += _clamp(v)

    gad_total = sum(_clamp((answers or {}).get(f"q{i}", 0)) for i in range(1, 8))
    phq_total = sum(_clamp((answers or {}).get(f"q{i}", 0)) for i in range(8, 13))
    total = gad_total + phq_total

    # 兼容前端已有 0-9 展示卡片
    anxiety_score_0_9 = round(gad_total * 9 / 21)
    mood_score_0_9 = round(phq_total * 9 / 15)
    stress_score_0_9 = min(9, round(((gad_total / 21) * 0.6 + (phq_total / 15) * 0.4) * 9))

    def lv0_9(v: int) -> Literal["low", "mid", "high"]:
        if v >= 7:
            return "high"
        if v >= 4:
            return "mid"
        return "low"

    tag = "well"
    title = "心理状态良好"
    interpretation = "从标准化筛查结果看，你当前整体状态相对稳定。若有波动，也更像可调节的短期压力反应。"

    if phq_total >= 10 or gad_total >= 15:
        tag, title = "stress_overload", "压力过大"
        interpretation = "标准化结果提示你近期负担较重，焦虑或低落反应偏明显，建议优先减负并尽早获得支持。"
    elif gad_total >= 10:
        tag, title = "anxiety_moderate", "中度焦虑倾向"
        interpretation = "标准化结果显示近期焦虑反应偏多，可能伴随持续担心、放松困难或身体紧绷。"
    elif gad_total >= 5:
        tag, title = "anxiety_mild", "轻度焦虑倾向"
        interpretation = "标准化结果显示你在部分情境下更容易紧张担心，这是常见的压力反应。"
    elif phq_total >= 6:
        tag, title = "mood_fluctuation", "轻中度情绪波动"
        interpretation = "标准化结果显示你近期可能存在持续低落或精力下降，情绪需要更多照顾与恢复。"
    elif dims["sleep"] >= 2 and (gad_total >= 5 or phq_total >= 4):
        tag, title = "sleep_affected", "睡眠受影响"
        interpretation = "你的睡眠可能正被压力或情绪牵动，先把夜间节律稳住会很关键。"

    actions: List[str]
    auto_message: str
    if tag == "stress_overload":
        actions = [
            "做一次“减负清单”：分成必须今天做 / 本周做 / 可以放下。先只抓 1 件必须的。",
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
            "找一个安全的人或地点：和朋友聊 10 分钟 / 去图书馆坐一会儿，让自己不那么孤单。",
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
            "每天给自己 10 分钟“什么都不证明”的时间：散步 / 拉伸 / 静坐都可以。",
            "用一句更温柔的话替换责备：把“我怎么这么差”换成“我已经很努力了，我先稳住”。",
            "睡前把明天要做的事写成 3 条就停，给大脑一个收尾信号。",
        ]
        auto_message = (
            f"我看到了你的测评结果：**{title}**。\n\n{interpretation}\n\n"
            "我想用更温柔的方式陪你做一个小闭环：此刻对你来说，最需要先被照顾的是睡眠、学业压力，还是人际关系里的那份委屈？"
        )

    overall = {
        "dims": {
            "anxiety": {
                "score": anxiety_score_0_9,
                "level": lv0_9(anxiety_score_0_9),
                "raw": gad_total,
                "max": 21,
                "scale": "GAD-7",
            },
            "stress": {"score": stress_score_0_9, "level": lv0_9(stress_score_0_9)},
            "mood": {
                "score": mood_score_0_9,
                "level": lv0_9(mood_score_0_9),
                "raw": phq_total,
                "max": 15,
                "scale": "PHQ-core(5)",
            },
            "social": {"score": dims["social"], "level": "mid" if dims["social"] >= 2 else "low"},
            "sleep": {"score": dims["sleep"], "level": "mid" if dims["sleep"] >= 2 else "low"},
            "self": {"score": dims["self"], "level": "mid" if dims["self"] >= 2 else "low"},
        },
        "total": {"score": total, "level": "high" if total >= 20 else ("mid" if total >= 10 else "low")},
    }

    return {
        "tag": tag,
        "title": title,
        "interpretation": interpretation,
        "actions": actions,
        "overall": overall,
        "auto_message": auto_message,
        "standard_scale_note": "本测评采用标准化筛查题项（GAD-7 + PHQ 核心 5 题），共 12 题，仅用于心理状态初筛，不替代临床诊断。",
    }

