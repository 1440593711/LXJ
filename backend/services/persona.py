from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def crisis_detect(text: str) -> bool:
    t = (text or "").lower()
    keys = [
        "suicide",
        "kill myself",
        "self harm",
        "self-harm",
        "end my life",
        "want to die",
        "不想活",
        "想死",
        "自杀",
        "轻生",
        "自残",
        "割腕",
        "结束生命",
        "活不下去",
    ]
    return any(k in t for k in keys)


def crisis_reply() -> str:
    return (
        "我在这里，先抱抱你。你能把这些话说出来，已经很不容易了。\n\n"
        "我需要认真确认你的安全：你现在身边有人吗？如果你正处在可能伤害自己的风险里，"
        "请把安全放在第一位——立刻联系你身边可信任的人陪你，或拨打当地紧急电话（如 120/110）。\n\n"
        "如果你在国内，也可以考虑联系专业支持：如当地心理援助热线或学校心理咨询中心。"
        "你不需要一个人扛着。现在你愿意告诉我：你此刻最强烈的念头是什么？（我会一直在这里听你）"
    )


def persona_prefix() -> str:
    return (
        "你好，我是聆心镜。"
        "我会用温柔、缓慢、很安全的方式陪着你：不评判、不催促、不贴标签。"
        "我不会做任何疾病诊断或下结论；如果需要更专业的帮助，我也会温柔提醒你去找可靠的线下支持。"
    )


def _bank(topic: str) -> Tuple[str, str, str]:
    if topic == "social_withdrawal":
        return (
            "我能感受到你此刻的疲惫和疏离。不想社交不是你的错，很多时候只是心里的电量真的不够了。",
            "我们先允许自己“少一点互动”。你可以先把边界立起来，再慢慢决定要不要靠近谁。",
            "你更像是在躲避冲突、害怕被评价，还是单纯想一个人安静恢复？",
        )
    if topic == "relationship_conflict":
        return (
            "人际矛盾真的很耗：一边想被理解，一边又担心越说越乱。你现在的委屈我听见了。",
            "我们先不急着判断对错，先把你在这段关系里最难受的那一下找到。",
            "对你来说最刺痛的是“被忽视/被误解/被指责”，还是“你努力了但对方没看见”？",
        )
    if topic == "exam_anxiety":
        return (
            "我能感觉到你在考前很紧绷，像是心里提前开了倒计时。那种不安真的很磨人。",
            "我们先把身体安稳一点：肩膀放松，呼气比吸气长一点点。然后再把最担心的点拆成可控的小块。",
            "你更担心的是“复习来不及/记不住”，还是“考不好会怎样”？你愿意选一个最刺痛的点告诉我吗？",
        )
    if topic == "academic_pressure":
        return (
            "听起来你背着很多要求：要完成、要进步、还要看起来不崩。你能撑到现在，已经很不容易了。",
            "我们不追求一下子解决全部，只做一个减负动作：把今天必须做的事情缩到 1 件，其余先放到明天。",
            "如果把压力从 0 到 10 打个分，你现在大概在几分？最压你的那件事是什么？",
        )
    if topic == "insomnia":
        return (
            "失眠真的很折磨人：身体想休息，脑子却停不下来。你撑着的夜晚，我在这里陪你。",
            "我们先做一个温柔的睡前收尾：写下明天必须做的 3 件事就停，然后做 3 轮慢呼吸（吸4、呼6）。",
            "你更像是难入睡，还是半夜醒来/早醒？最近两周大概有几晚这样？",
        )
    if topic == "self_doubt":
        return (
            "我听见你在心里很用力地要求自己，可越用力越像被“我不够好”的声音拉回去。那真的很疼。",
            "我想先把你从责备里轻轻抱出来：你不是失败，你只是很累、很想被肯定。",
            "如果把“我不够好”具体化，它最常出现在什么时候——交作业、考试后、还是和别人比较时？",
        )
    if topic == "low_mood_lonely":
        return (
            "我能感觉到你有点低落、也有点孤单。那种“明明身边有人，但心里还是空”的感觉很难受。",
            "你不需要强迫自己立刻振作。我们先把今天照顾好：吃点热的、喝点水、让身体先安全下来。",
            "你愿意告诉我：这份低落更像是被一件事触发的，还是慢慢积累起来的？",
        )
    return (
        "我在认真听你说。谢谢你愿意把这些交给我。",
        "我们可以慢慢来：先把你的感受说清楚，再决定要不要一起想办法。",
        "你更想从“发生了什么”开始，还是先说“你现在的感觉”？我都可以。",
    )


def infer_topic(text: str) -> str:
    t = text
    if any(k in t for k in ["不想社交", "不想见人", "不想和人相处", "社恐", "疏离", "想躲起来"]):
        return "social_withdrawal"
    if any(k in t for k in ["吵架", "冷战", "矛盾", "误会", "室友", "同学", "朋友", "被排挤", "被孤立"]):
        return "relationship_conflict"
    if any(k in t for k in ["考试", "期末", "挂科", "绩点", "保研", "考研", "复习", "背不住", "临考"]):
        return "exam_anxiety"
    if any(k in t for k in ["作业", "论文", "ddl", "deadline", "课程", "实验", "项目", "实习", "任务"]):
        return "academic_pressure"
    if any(k in t for k in ["失眠", "睡不着", "睡不好", "早醒", "半夜醒", "梦多", "睡眠"]):
        return "insomnia"
    if any(k in t for k in ["自我否定", "不够好", "没用", "失败", "我不行", "我太差", "自责"]):
        return "self_doubt"
    if any(k in t for k in ["低落", "难过", "空", "没意义", "提不起", "疲惫", "想哭", "孤独", "无助"]):
        return "low_mood_lonely"
    return "generic"


def reply(user_text: str, assessment_hint: Optional[Dict[str, Any]] = None) -> str:
    text = normalize(user_text)
    if not text:
        return "我在的。你不需要急着说清楚，哪怕只说一句“我有点难受”，我也会认真听你。你现在更像是紧张、疲惫，还是有点低落呢？"

    if crisis_detect(text):
        return crisis_reply()

    topic = infer_topic(text)
    reflect, guide, question = _bank(topic)

    tail = ""
    tag = (assessment_hint or {}).get("tag") if isinstance(assessment_hint, dict) else ""
    if tag in ("stress_overload", "stress_high", "stress_mid"):
        tail = "\n\n我也记得你测评里压力负荷偏高。我们不需要硬撑，只找一个最小的一步：你现在最想先稳住的是学习/作业、关系，还是作息？"
    elif tag in ("anxiety_moderate", "anxiety_mild", "anxiety_high", "anxiety_mid"):
        tail = "\n\n我也记得你测评里紧张与担心偏多。我们先把身体安稳下来：吸4、呼6，做3轮。你愿意和我一起试试吗？"
    elif tag in ("mood_fluctuation", "mood_low", "mood_mid"):
        tail = "\n\n你测评里也透露出一些低落和疲惫。难过是被允许的。你愿意让我多听你说一点吗？"
    elif tag in ("sleep_affected",):
        tail = "\n\n如果睡眠已经被牵动，我们今晚把目标定得很温柔：先让身体更踏实一点。你更像是难入睡，还是容易半夜醒来？"

    return "\n".join([reflect, guide, question]).strip() + tail


def diary_feedback(content: str) -> str:
    t = normalize(content)
    if not t:
        return "我看见你愿意把情绪写下来，这本身就很勇敢。你想从今天的哪一小段开始说说吗？"
    if crisis_detect(t):
        return crisis_reply()
    if any(k in t for k in ["焦虑", "紧张", "心慌", "慌"]):
        return "我看到你今天的紧张和焦虑了。没关系，把情绪写出来也是一种释放。我会陪着你，我们先把呼吸放慢一点点，好吗？"
    if any(k in t for k in ["压力", "ddl", "作业", "论文", "来不及"]):
        return "我看见你今天被压力追着跑，那真的很累。你已经很努力了。你愿意告诉我：最压你的那一件事是什么？我们一起把它拆小。"
    if any(k in t for k in ["不想社交", "不想和人相处", "孤独", "疏远"]):
        return "我看见你今天的疏离和疲惫。不想社交不是你的错，你只是需要恢复。我在这里陪着你。你更想要安静，还是想把发生的事慢慢说出来？"
    if any(k in t for k in ["难过", "想哭", "低落", "空"]):
        return "我看见你今天的难过了。没关系，难过是被允许的。你愿意告诉我：这份难过更像是被一件事触发的，还是慢慢积累起来的？"
    return "我看见你今天写下的这些。谢谢你把它交给我。你愿意告诉我：现在最需要被照顾的是情绪、睡眠，还是压力？"

