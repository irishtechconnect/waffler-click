# Waffler architecture

## Request flow

1. The browser serves `app/templates/index.html`, styles, and client-side chat code.
2. The frontend calls Flask JSON endpoints under `/api`.
3. `app/routes.py` validates messages, model selection, conversation IDs, and guest-session credentials.
4. Conversation and message records are persisted through SQLAlchemy models in `app/models.py`.
5. `app/inference.py` sends the conversation context to the configured OpenRouter endpoint using `OPENROUTER_API_KEY` from the server environment.
6. The provider response is returned to the frontend and the exchange is committed to the database.

## Main modules

- `app/__init__.py`: Flask application factory and blueprint registration
- `app/config.py`: environment-based application/database configuration
- `app/extensions.py`: SQLAlchemy extension
- `app/frontend.py`: homepage route
- `app/routes.py`: health, model, chat, and conversation APIs
- `app/models.py`: relational data models
- `app/inference.py`: model catalogue and inference adapter
- `app/templates/index.html`: Waffler interface shell
- `app/static/css/style.css`: visual system and responsive styling
- `app/static/js/chat.js`: client chat, history, session token, and Markdown UI

## Persistence and session model

Guest access uses a random token issued to the browser. The server stores a SHA-256 digest rather than the raw token. The guest session has a 30-minute rolling idle expiry. Conversations and messages are stored in the database; the browser's session token is required to retrieve the associated history.

## Deployment boundary

The public repository contains application source and generic deployment documentation. Production database contents, environment variables, API keys, hosting account data, logs, backups, and private user conversations are outside the repository.
