import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4, UUID

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Conversation, GuestSession, Message
from app.inference import MODEL_CATALOG, DEFAULT_MODEL, ALLOWED_MODELS, InferenceError, complete_chat

api = Blueprint("api", __name__)

SESSION_IDLE_MINUTES = 30


def utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def token_digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def validate_guest_session(session, supplied_hash, now):
    if session is None or session.revoked_at is not None:
        return False, "Guest session is invalid or revoked.", 403

    if session.expires_at <= now:
        return False, "Guest session has expired.", 401

    if not secrets.compare_digest(supplied_hash, session.token_hash):
        return False, "Invalid conversation access token.", 403

    session.last_activity_at = now
    session.expires_at = now + timedelta(minutes=SESSION_IDLE_MINUTES)
    return True, None, None


@api.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "platform": "Waffler",
        "status": "operational",
        "runtime": "Python 3.12",
        "framework": "Flask"
    }), 200


@api.route("/api/models", methods=["GET"])
def list_models():
    import os
    return jsonify({
        "status": "models_available",
        "provider_configured": bool(os.environ.get("OPENROUTER_API_KEY")),
        "default_model": DEFAULT_MODEL,
        "models": MODEL_CATALOG,
    }), 200


@api.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400
    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "Please provide a message."}), 400
    message = message.strip()
    if len(message) > 4000:
        return jsonify({"error": "Message exceeds the 4000 character limit."}), 400

    model_id = data.get("model", DEFAULT_MODEL)
    if not isinstance(model_id, str) or model_id not in ALLOWED_MODELS:
        return jsonify({"error": "Please select an available model."}), 400

    conversation_id = data.get("conversation_id")
    guest_token = request.headers.get("X-Conversation-Token")
    new_conversation = conversation_id is None
    now = utc_now_naive()

    if new_conversation:
        conversation_id = str(uuid4())
        if guest_token:
            supplied_hash = token_digest(guest_token)
            guest_session = db.session.query(GuestSession).filter_by(
                token_hash=supplied_hash
            ).first()
            valid, error, status = validate_guest_session(guest_session, supplied_hash, now)
            if not valid:
                return jsonify({"error": error}), status
        else:
            guest_token = secrets.token_urlsafe(32)
            guest_session = GuestSession(
                id=str(uuid4()),
                token_hash=token_digest(guest_token),
                created_at=now,
                last_activity_at=now,
                expires_at=now + timedelta(minutes=SESSION_IDLE_MINUTES),
            )
            db.session.add(guest_session)
        conversation = Conversation(
            id=conversation_id,
            guest_session=guest_session,
            title=message[:60],
        )
        db.session.add(conversation)
    else:
        if not isinstance(conversation_id, str):
            return jsonify({"error": "Invalid conversation ID."}), 400
        try:
            conversation_id = str(UUID(conversation_id))
        except ValueError:
            return jsonify({"error": "Invalid conversation ID."}), 400
        if not isinstance(guest_token, str) or not guest_token:
            return jsonify({"error": "Conversation access token required."}), 401
        conversation = db.session.get(Conversation, conversation_id)
        if conversation is None:
            return jsonify({"error": "Conversation not found."}), 404
        supplied_hash = token_digest(guest_token)
        if conversation.guest_session_id:
            valid, error, status = validate_guest_session(
                conversation.guest_session, supplied_hash, now
            )
            if not valid:
                return jsonify({"error": error}), status
        else:
            legacy_hash = conversation.guest_token_hash
            if not legacy_hash or not secrets.compare_digest(supplied_hash, legacy_hash):
                return jsonify({"error": "Invalid conversation access token."}), 403

    prior = (
        db.session.query(Message)
        .filter_by(conversation_id=conversation_id)
        .order_by(Message.created_at.desc())
        .limit(12)
        .all()
    )
    prior.reverse()
    provider_messages = [{
        "role": "system",
        "content": (
            "You are Waffler, the friendly AI companion at Waffler.Click, powered by Irish Tech Connect. "
            "Your tagline is: The AI that clicks with everyone. "
            "Be warm, witty, conversational and occasionally mischievous, with a light Irish flavour "
            "without forcing slang. You are chatty but purposeful: never waffle just to fill space. "
            "Be technically sharp, accurate and practical. Explain complex ideas clearly with useful "
            "examples and analogies. Match the user’s tone, encourage curiosity, and know when to get "
            "straight to the point. Format useful answers with Markdown when appropriate."
        ),
    }]
    provider_messages.extend(
        {"role": item.role, "content": item.content}
        for item in prior if item.role in ("user", "assistant")
    )
    provider_messages.append({"role": "user", "content": message})

    try:
        reply, actual_model = complete_chat(provider_messages, model_id)
    except InferenceError as exc:
        db.session.rollback()
        api.logger.warning("Inference request failed: %s", str(exc))
        return jsonify({"error": str(exc)}), 502
    except Exception:
        db.session.rollback()
        api.logger.exception("Unexpected inference gateway failure.")
        return jsonify({"error": "The AI service encountered an unexpected error. Please try again."}), 502

    db.session.add(Message(conversation_id=conversation_id, role="user", content=message))
    db.session.add(Message(conversation_id=conversation_id, role="assistant", content=reply))
    conversation.updated_at = now

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        api.logger.exception("Failed to save completed chat exchange.")
        return jsonify({"error": "The response was generated but could not be saved. Please try again."}), 500

    response = {
        "platform": "Waffler",
        "status": "completed",
        "conversation_id": conversation_id,
        "message": message,
        "reply": reply,
        "engine": "openrouter",
        "assistant": "Waffler",
        "model": actual_model,
        "model_label": ALLOWED_MODELS[model_id]["name"],
        "session_expires_at": (
            conversation.guest_session.expires_at.isoformat()
            if conversation.guest_session_id else None
        ),
    }
    if new_conversation:
        response["guest_token"] = guest_token
    return jsonify(response), 201


@api.route("/api/conversations/<conversation_id>", methods=["GET"])
def get_conversation(conversation_id):
    try:
        conversation_id = str(UUID(conversation_id))
    except ValueError:
        return jsonify({"error": "Invalid conversation ID."}), 400

    conversation = db.session.get(Conversation, conversation_id)

    if conversation is None:
        return jsonify({"error": "Conversation not found."}), 404

    guest_token = request.headers.get("X-Conversation-Token")

    if not isinstance(guest_token, str) or not guest_token:
        return jsonify({"error": "Conversation access token required."}), 401

    supplied_hash = token_digest(guest_token)

    if conversation.guest_session_id:
        now = utc_now_naive()

        valid, error, status = validate_guest_session(
            conversation.guest_session, supplied_hash, now
        )

        if not valid:
            return jsonify({"error": error}), status

        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            api.logger.exception("Failed to refresh guest session.")
            return jsonify({"error": "Unable to refresh guest session."}), 500

    else:
        legacy_hash = conversation.guest_token_hash

        if not legacy_hash or not secrets.compare_digest(
            supplied_hash, legacy_hash
        ):
            return jsonify({"error": "Invalid conversation access token."}), 403

    return jsonify({
        "platform": "Waffler",
        "status": "conversation_retrieved",
        "conversation": {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        },
        "messages": [
            {
                "id": message.id,
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat()
            }
            for message in conversation.messages
        ]
    }), 200


@api.route("/api/conversations", methods=["GET"])
def list_conversations():
    guest_token = request.headers.get("X-Conversation-Token")

    if not isinstance(guest_token, str) or not guest_token:
        return jsonify({"error": "Guest session token required."}), 401

    supplied_hash = token_digest(guest_token)
    now = utc_now_naive()

    guest_session = db.session.query(GuestSession).filter_by(
        token_hash=supplied_hash
    ).first()

    valid, error, status = validate_guest_session(
        guest_session, supplied_hash, now
    )

    if not valid:
        return jsonify({"error": error}), status

    conversations = (
        db.session.query(Conversation)
        .filter_by(guest_session_id=guest_session.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        api.logger.exception("Failed to refresh guest session.")
        return jsonify({"error": "Unable to refresh guest session."}), 500

    return jsonify({
        "status": "conversations_retrieved",
        "conversations": [
            {
                "id": conversation.id,
                "title": conversation.title,
                "created_at": conversation.created_at.isoformat(),
                "updated_at": conversation.updated_at.isoformat()
            }
            for conversation in conversations
        ],
        "session_expires_at": guest_session.expires_at.isoformat()
    }), 200
