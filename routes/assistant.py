"""AI Chat Assistant routes backed by live student academic & progress data."""

from flask import Blueprint, jsonify, request
from database import db
from database.models import User, ChatMessage
from ai_engine.chatbot import StudyAssistantBot
from routes.helpers import login_required, load_user_context

assistant_bp = Blueprint("assistant", __name__)
bot = StudyAssistantBot()


@assistant_bp.get("/chat/history")
@login_required
def get_chat_history(user: User):
    messages = (
        ChatMessage.query.filter_by(user_id=user.id)
        .order_by(ChatMessage.id.asc())
        .all()
    )
    return jsonify({"messages": [m.to_dict() for m in messages]}), 200


@assistant_bp.post("/chat")
@login_required
def send_chat_message(user: User):
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("message", "")).strip()
    if not prompt:
        return jsonify({"error": "Please enter a question for the AI Study Assistant."}), 400

    ctx = load_user_context(user)
    response = bot.answer(
        question=prompt,
        user=ctx["user_dict"],
        subjects=ctx["subjects"],
        assessments=ctx["assessments"],
        schedule_slots=ctx["schedule_slots"],
        study_logs=ctx["study_logs"],
        streak_days=ctx["streak_days"],
    )

    user_msg = ChatMessage(
        user_id=user.id,
        sender="user",
        message=prompt,
        intent=response["intent"],
    )
    bot_msg = ChatMessage(
        user_id=user.id,
        sender="assistant",
        message=response["reply"],
        intent=response["intent"],
    )
    db.session.add(user_msg)
    db.session.add(bot_msg)
    db.session.commit()

    return jsonify({
        "user_message": user_msg.to_dict(),
        "assistant_message": bot_msg.to_dict(),
    }), 200


@assistant_bp.delete("/chat/history")
@login_required
def clear_chat_history(user: User):
    ChatMessage.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    return jsonify({"message": "Chat history cleared."}), 200
