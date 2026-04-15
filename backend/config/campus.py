from __future__ import annotations

from typing import Dict


def counseling_center_info() -> Dict[str, str]:
    # Demo defaults; can be replaced by school-specific config
    return {
        "name": "本校心理咨询中心（示例）",
        "hours": "周一至周五 14:00-18:00",
        "location": "大学生活动中心 3F 心理辅导室",
        "contact": "电话：010-0000-0000（示例）",
        "note": "可对接本校心理咨询中心预约系统，一键预约专业咨询。",
        "booking_url": "",
    }

