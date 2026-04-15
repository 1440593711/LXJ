from __future__ import annotations

from typing import Dict, List


def resources_catalog() -> List[Dict[str, str]]:
    """
    Public resources. Keep it lightweight and practical.
    `tags` is a comma-separated set used for recommendation routing.
    """
    return [
        {
            "id": "mindful-breathing-audio",
            "title": "正念呼吸放松音频（10分钟）",
            "type": "audio",
            "scene": "考前焦虑、睡前紧张、思绪杂乱时",
            "tags": "anxiety,sleep,calm",
            "url": "https://www.uclahealth.org/sites/default/files/documents/11/meditation-10-minutes.mp3",
        },
        {
            "id": "box-breathing",
            "title": "方框呼吸（4-4-4-4）小练习",
            "type": "text",
            "scene": "心慌、紧张、上台/面试前",
            "tags": "anxiety,exam,calm",
            "content": "吸气4秒 → 屏息4秒 → 呼气4秒 → 屏息4秒，循环4轮。\n如果中途不舒服就停下来，轻轻回到自然呼吸。",
        },
        {
            "id": "emotion-writing-template",
            "title": "情绪书写模板（3分钟）",
            "type": "template",
            "scene": "委屈、烦躁、压力大、想哭但说不清楚时",
            "tags": "mood,stress,relationship,self",
            "content": "1）我此刻最强烈的感受是：____。\n2）它更像出现在身体的哪里：____。\n3）我在担心/在意的是：____。\n4）我能做的最小一步是：____。\n5）我想对自己说一句更温柔的话：____。",
        },
        {
            "id": "ddl-plan",
            "title": "DDL 压力管理：25分钟轻量计划",
            "type": "text",
            "scene": "作业/论文/DDL 堆叠、做不完就自责时",
            "tags": "stress,academic,plan",
            "content": "把任务切成 25分钟一段：\n- 先写下“这一段只做什么”（越具体越好）\n- 25分钟结束就停 5分钟\n- 完成一段就打勾，不评判自己",
        },
        {
            "id": "sleep-winddown",
            "title": "睡前收尾清单（不超过5分钟）",
            "type": "text",
            "scene": "入睡困难、睡前胡思乱想",
            "tags": "sleep,anxiety,calm",
            "content": "1）写下明天必须做的 3 件事就停。\n2）把灯光调暗一点点。\n3）做 3 轮慢呼吸：吸4、呼6。\n4）对自己说：今晚我只需要比刚才轻一点点。",
        },
        {
            "id": "campus-psychoedu",
            "title": "高校心理科普：压力与焦虑是怎么回事？",
            "type": "article",
            "scene": "想理解自己的反应，不再把自己当成“有问题的人”",
            "tags": "psychoedu,anxiety,stress",
            "url": "https://www.apa.org/topics/anxiety",
        },
    ]


def recommend_resource_ids(tag: str) -> List[str]:
    # Map assessment tag -> resource ids
    tag = (tag or "").strip()
    if tag in ("stress_overload", "stress_high", "stress_mid"):
        return ["ddl-plan", "emotion-writing-template", "campus-psychoedu"]
    if tag in ("anxiety_moderate", "anxiety_mild", "anxiety_high", "anxiety_mid"):
        return ["mindful-breathing-audio", "box-breathing", "sleep-winddown"]
    if tag in ("mood_fluctuation", "mood_low", "mood_mid"):
        return ["emotion-writing-template", "sleep-winddown", "campus-psychoedu"]
    if tag in ("sleep_affected",):
        return ["sleep-winddown", "mindful-breathing-audio", "box-breathing"]
    return ["emotion-writing-template", "campus-psychoedu"]

