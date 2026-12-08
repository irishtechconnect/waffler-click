from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    conversations = db.relationship(
        "Conversation",
        back_populates="user",
        lazy=True
    )


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.String(36), primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    guest_session_id = db.Column(
        db.String(36),
        db.ForeignKey("guest_sessions.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    guest_token_hash = db.Column(db.String(64), nullable=True, index=True)
    title = db.Column(db.String(255), nullable=False, default="New conversation")
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user = db.relationship("User", back_populates="conversations")

    guest_session = db.relationship(
        "GuestSession",
        back_populates="conversations"
    )
    messages = db.relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="Message.created_at"
    )


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    conversation_id = db.Column(
        db.String(36),
        db.ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    conversation = db.relationship(
        "Conversation",
        back_populates="messages"
    )


class GuestSession(db.Model):
    __tablename__ = "guest_sessions"

    id = db.Column(db.String(36), primary_key=True)

    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    last_activity_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False,
        index=True
    )

    revoked_at = db.Column(
        db.DateTime,
        nullable=True
    )

    conversations = db.relationship(
        "Conversation",
        back_populates="guest_session",
        cascade="all, delete-orphan",
        lazy=True
    )
