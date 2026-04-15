from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from config.campus import counseling_center_info
from config.resources import recommend_resource_ids, resources_catalog
from services import persona
from services.assessment import answer_options, assessment_questions, score as score_assessment
from services.storage import append_diary_entry, delete_diary_entry, load_diary_entries, stats_increment, stats_read
from services.crypto import anonymize_session


def create_app() -> Flask:
    base_dir = __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0]
    frontend_dir = base_dir.replace("\\backend", "\\frontend").replace("/backend", "/frontend")
    app = Flask(__name__, static_folder=None)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    sessions: Dict[str, Dict[str, Any]] = {}

    def get_session(session_id: str) -> Dict[str, Any]:
        if session_id not in sessions:
            sessions[session_id] = {
                "messages": [],
                "assessment": None,
                "anon_id": anonymize_session(session_id),
            }
        return sessions[session_id]

    @app.get("/")
    def index() -> Any:
        return send_from_directory(frontend_dir, "index.html")

    @app.get("/styles.css")
    def styles() -> Any:
        return send_from_directory(frontend_dir, "styles.css")

    @app.get("/app.js")
    def app_js() -> Any:
        return send_from_directory(frontend_dir, "app.js")

    @app.get("/health")
    def health() -> Any:
        return jsonify({"ok": True})

    @app.post("/api/session")
    def new_session() -> Any:
        session_id = str(uuid.uuid4())
        get_session(session_id)
        return jsonify({"session_id": session_id})

    @app.get("/api/history")
    def history() -> Any:
        session_id = normalize_text(request.args.get("session_id", ""))
        if not session_id:
            return jsonify({"error": "missing session_id"}), 400
        s = get_session(session_id)
        return jsonify(
            {
                "session_id": session_id,
                "messages": s["messages"],
                "assessment": s["assessment"],
            }
        )

    @app.post("/api/chat")
    def chat() -> Any:
        payload = request.get_json(silent=True) or {}
        session_id = persona.normalize(payload.get("session_id", "")) or str(uuid.uuid4())
        user_message = persona.normalize(payload.get("message", ""))

        s = get_session(session_id)
        assessment_hint = s.get("assessment") if isinstance(s.get("assessment"), dict) else None

        if not s["messages"]:
            s["messages"].append(
                {
                    "role": "assistant",
                    "content": persona.persona_prefix()
                    + "\n\n聆心镜·温柔陪伴每一刻。你不需要把一切讲得很清楚。你愿意先告诉我：你最近最想被理解的一件事是什么？",
                    "ts": datetime.now(timezone.utc).isoformat(),
                }
            )

        s["messages"].append({"role": "user", "content": user_message, "ts": datetime.now(timezone.utc).isoformat()})

        # Persona reply (richer topic coverage)
        reply = persona.reply(user_message, assessment_hint=assessment_hint)

        s["messages"].append({"role": "assistant", "content": reply, "ts": datetime.now(timezone.utc).isoformat()})

        return jsonify(
            {
                "session_id": session_id,
                "reply": reply,
                "messages": s["messages"][-20:],
                "suggestions": [],  # frontend will use /api/suggestions after enhancements
            }
        )

    @app.post("/api/assessment")
    def assessment() -> Any:
        payload = request.get_json(silent=True) or {}
        session_id = persona.normalize(payload.get("session_id", "")) or str(uuid.uuid4())
        answers = payload.get("answers", {}) or {}
        if not isinstance(answers, dict):
            return jsonify({"error": "answers must be an object"}), 400

        scored = score_assessment(answers)
        s = get_session(session_id)
        s["assessment"] = scored

        if not s["messages"]:
            s["messages"].append(
                {
                    "role": "assistant",
                    "content": persona.persona_prefix()
                    + "\n\n如果你愿意，我们可以先从一个小小的自我测评开始，看看你最近更像是在焦虑、压力，还是低落里。",
                    "ts": datetime.now(timezone.utc).isoformat(),
                }
            )

        s["messages"].append(
            {"role": "assistant", "content": scored["auto_message"], "ts": datetime.now(timezone.utc).isoformat()}
        )

        # stats (aggregated only)
        stats_increment("stats_assessment.json", scored["tag"], 1)

        return jsonify(
            {
                "session_id": session_id,
                "report": scored,
                "auto_message": scored["auto_message"],
                "recommend_resources": recommend_resource_ids(scored["tag"]),
            }
        )

    @app.get("/api/suggestions")
    def suggestions() -> Any:
        session_id = persona.normalize(request.args.get("session_id", ""))
        if not session_id:
            return jsonify({"error": "missing session_id"}), 400
        s = get_session(session_id)
        assessment = s.get("assessment") if isinstance(s.get("assessment"), dict) else None
        tag = (assessment or {}).get("tag") if isinstance(assessment, dict) else ""
        # small, clickable prompts (like “智能学伴”)
        base = [
            "我现在有点难受但说不清楚，你能陪我把感觉理一理吗？",
            "我最近睡不太好，脑子停不下来，你能带我做个睡前放松吗？",
            "我有点委屈，你能先接住我，再陪我想想怎么办吗？",
            "我压力有点大，你能帮我把任务拆成一个今晚就能做的小步骤吗？",
            "我不太想和人相处，你能先陪我安静一下吗？",
            "我想要一些自助资源，适合现在的我。",
        ]
        if tag == "stress_overload":
            sug = [
                "我被任务压得喘不过气，你能帮我做一个“减负清单”吗？",
                "我担心来不及，你能帮我做一个轻量学习/作业计划吗？",
                "我做不完就会自责，你能陪我练习“足够好”吗？",
                *base,
            ][:8]
        elif tag in ("anxiety_moderate", "anxiety_mild"):
            sug = [
                "我总担心最坏结果，你能教我一个把担心放轻的练习吗？",
                "我现在有点心慌，你能带我做 2 分钟呼吸放松吗？",
                "我睡前容易胡思乱想，你能给我一个温柔的睡前仪式吗？",
                *base,
            ][:8]
        elif tag in ("mood_fluctuation", "sleep_affected"):
            sug = [
                "我提不起劲很疲惫，你能先陪我稳定情绪吗？",
                "我最近有点孤独，你能陪我聊聊吗？",
                "我总觉得自己不够好，你能先接住我吗？",
                *base,
            ][:8]
        else:
            sug = base[:8]
        return jsonify({"session_id": session_id, "suggestions": sug, "tag": tag})

    @app.get("/api/assessment/questions")
    def assessment_questions_api() -> Any:
        return jsonify({"questions": assessment_questions(), "options": answer_options()})

    @app.get("/api/resources")
    def resources_api() -> Any:
        session_id = persona.normalize(request.args.get("session_id", ""))
        tag = persona.normalize(request.args.get("tag", ""))
        rec_ids = set(recommend_resource_ids(tag))
        if session_id:
            s = get_session(session_id)
            a = s.get("assessment") if isinstance(s.get("assessment"), dict) else None
            if a and not tag:
                rec_ids = set(recommend_resource_ids(a.get("tag", "")))
        items = resources_catalog()
        recommended = [r for r in items if r.get("id") in rec_ids]
        return jsonify({"recommended": recommended, "items": items})

    @app.get("/api/campus/counseling-info")
    def counseling_info() -> Any:
        return jsonify({"info": counseling_center_info()})

    @app.post("/api/campus/appointment")
    def counseling_appointment() -> Any:
        payload = request.get_json(silent=True) or {}
        # placeholder: return fields for future SaaS integration
        return jsonify(
            {
                "ok": True,
                "note": "可对接本校心理咨询中心预约系统（占位接口）。",
                "payload_received": {
                    "name": payload.get("name", ""),
                    "preferred_time": payload.get("preferred_time", ""),
                    "contact": payload.get("contact", ""),
                },
            }
        )

    @app.get("/api/diary")
    def diary_list() -> Any:
        entries = load_diary_entries()
        return jsonify({"items": entries})

    @app.post("/api/diary")
    def diary_save() -> Any:
        payload = request.get_json(silent=True) or {}
        content = persona.normalize(payload.get("content", ""))
        mood = persona.normalize(payload.get("mood", ""))
        date = persona.normalize(payload.get("date", ""))
        entry_id = str(uuid.uuid4())
        ts = datetime.now(timezone.utc).isoformat()
        append_diary_entry({"id": entry_id, "date": date, "mood": mood, "content": content, "ts": ts})

        if mood:
            stats_increment("stats_diary_mood.json", mood, 1)
        fb = persona.diary_feedback(content)
        return jsonify({"ok": True, "item": {"id": entry_id, "date": date, "mood": mood, "content": content, "ts": ts}, "ai_feedback": fb})

    @app.delete("/api/diary/<entry_id>")
    def diary_delete(entry_id: str) -> Any:
        normalized_entry_id = persona.normalize(entry_id)
        if not normalized_entry_id:
            return jsonify({"error": "missing entry_id"}), 400
        deleted = delete_diary_entry(normalized_entry_id)
        if not deleted:
            return jsonify({"error": "entry not found"}), 404
        return jsonify({"ok": True, "deleted_id": normalized_entry_id})

    @app.post("/api/multimodal/voice-emotion")
    def multimodal_voice() -> Any:
        payload = request.get_json(silent=True) or {}
        _ = payload.get("audio_base64") or payload.get("audio_url")
        return jsonify({"ok": True, "note": "语音情感识别扩展接口预留（占位）。", "result": {"emotion": "unknown", "confidence": 0.0}})

    @app.post("/api/multimodal/microexpression")
    def multimodal_microexpression() -> Any:
        payload = request.get_json(silent=True) or {}
        _ = payload.get("image_base64") or payload.get("image_url")
        return jsonify({"ok": True, "note": "微表情分析扩展接口预留（占位）。", "result": {"signal": "unknown", "confidence": 0.0}})

    @app.get("/api/stats/summary")
    def stats_summary() -> Any:
        return jsonify(
            {
                "ok": True,
                "note": "仅聚合统计，不含个人信息。",
                "assessment": stats_read("stats_assessment.json"),
                "diary_mood": stats_read("stats_diary_mood.json"),
            }
        )

    @app.post("/api/night/start")
    def night_start() -> Any:
        payload = request.get_json(silent=True) or {}
        session_id = normalize_text(payload.get("session_id", "")) or str(uuid.uuid4())
        s = get_session(session_id)
        s["night"] = {"step": 1, "answers": {}}
        question = "我们来做一个温柔的睡前 4 步小问答，好吗？第 1 步：此刻你的心情从 0-10 打个分，你会给几分？"
        s["messages"].append({"role": "assistant", "content": question, "ts": now_iso()})
        return jsonify({"session_id": session_id, "question": question})

    @app.post("/api/night/next")
    def night_next() -> Any:
        payload = request.get_json(silent=True) or {}
        session_id = normalize_text(payload.get("session_id", "")) or str(uuid.uuid4())
        answer = normalize_text(payload.get("answer", ""))
        s = get_session(session_id)
        night = s.get("night") if isinstance(s.get("night"), dict) else {"step": 0, "answers": {}}
        step = int(night.get("step", 0))
        answers = night.get("answers", {}) if isinstance(night.get("answers", {}), dict) else {}

        if step <= 0:
            s["night"] = {"step": 1, "answers": {}}
            step = 1

        if step == 1:
            answers["mood"] = answer
            q = "第 2 步：今天最让你累的那件事是什么？你可以只说关键词。"
            night = {"step": 2, "answers": answers}
        elif step == 2:
            answers["stressor"] = answer
            q = "第 3 步：今天有没有一件哪怕很小的事，让你稍微松了一口气？"
            night = {"step": 3, "answers": answers}
        elif step == 3:
            answers["relief"] = answer
            q = "第 4 步：明天你最想轻轻完成的一件“小任务”是什么？（越小越好）"
            night = {"step": 4, "answers": answers}
        else:
            answers["tiny_task"] = answer
            night = {"step": 5, "answers": answers}
            assessment = s.get("assessment") if isinstance(s.get("assessment"), dict) else None
            hint = assessment or {}
            tag = hint.get("tag")
            closing_lines = [
                "我看见你在努力把今天收好。谢谢你愿意把这些交给我。",
                "",
                f"你的心情评分：{answers.get('mood','')}",
                f"最累的事：{answers.get('stressor','')}",
                f"让你松口气的事：{answers.get('relief','')}",
                f"明天的小任务：{answers.get('tiny_task','')}",
                "",
            ]
            if tag in ("anxiety_high", "anxiety_mid"):
                closing_lines += [
                    "结合你之前测评里焦虑偏多，我想送你一个今晚就能做的“收尾”练习：",
                    "把明天要做的事写成 3 条，然后对自己说一句：我已经足够努力了，剩下的明天再慢慢来。",
                ]
            elif tag in ("stress_high", "stress_mid"):
                closing_lines += [
                    "结合你之前测评里压力偏高，今晚我们更适合“减负而不是硬撑”：",
                    "你的小任务已经够好了。其余的先放到明天，再按 25 分钟一段去做。",
                ]
            elif tag in ("mood_low", "mood_mid"):
                closing_lines += [
                    "结合你之前测评里低落偏多，今晚更重要的是“被照顾”：",
                    "如果可以，给自己一个热水澡或热饮，再把灯光调暗一点点，让身体先安全下来。",
                ]
            else:
                closing_lines += [
                    "今晚如果你愿意，我们用 3 轮慢呼吸把身体放松：吸 4 秒、呼 6 秒。",
                    "你不需要立刻变好，只要比刚才轻一点点就很好。",
                ]
            q = "\n".join(closing_lines).strip()
            s["messages"].append({"role": "assistant", "content": q, "ts": now_iso()})
            s["night"] = night
            return jsonify({"session_id": session_id, "done": True, "message": q})

        s["night"] = night
        s["messages"].append({"role": "user", "content": answer, "ts": now_iso()})
        s["messages"].append({"role": "assistant", "content": q, "ts": now_iso()})
        return jsonify({"session_id": session_id, "done": False, "question": q})

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
