# Waffler.Click ☘️

<p align="center">
  <a href="https://waffler.click">
    <img src="https://waffler.click/static/images/waffler-badge.jpg" alt="Waffler — The AI that clicks with everyone" width="320">
  </a>
</p>

**The AI that clicks with everyone.**

Waffler is a conversational AI web application created by **Irish Tech Connect**. It combines a Flask application, a responsive chat interface, server-side conversation persistence, guest-session access, and a provider-backed inference gateway.

- Live product: <https://waffler.click>
- Maintainer / parent project: <https://github.com/irishtechconnect>
- Repository: `irishtechconnect/waffler-click` (intended public repository)

## Source baseline

This initial public-source baseline is taken from the Waffler Clean v3 production package that was deployed and passed syntax/integrity checks in the live hosting environment. The repository includes the production app source and supporting launch files; historical patch scripts and old deployment snapshots are deliberately excluded.

## Features in this source release

- Flask application factory and API blueprints
- Chat endpoint and model catalogue endpoint
- Guest conversation tokens stored as SHA-256 digests
- Idle guest-session expiry and conversation history APIs
- SQLAlchemy models for users, conversations, messages, and guest sessions
- OpenRouter-compatible inference gateway; API credentials remain server-side
- Responsive Waffler-branded frontend and Markdown rendering
- cPanel / Passenger deployment script with a timestamped backup and rollback
- Health endpoint at `/api/health`

## Repository contents

```text
app/                       Flask backend and frontend assets
assets/brand/               Waffler brand and social-preview artwork
deploy/cpanel/              cPanel/Passenger deployment script
docs/                       Deployment and architecture notes
tests/                      Smoke tests
passenger_wsgi.py            cPanel Passenger adapter
wsgi.py                      WSGI application entry point
run.py                       Local development entry point
requirements.txt              Python dependencies
.env.example                 Configuration template (no real secrets)
```

## Requirements

- Python 3.12 (the production runtime used for this release)
- MariaDB/MySQL for the configured SQLAlchemy backend
- The dependencies in `requirements.txt`
- An OpenRouter API key, configured as a server environment variable, for live model inference

## Local development

1. Create and activate a Python 3.12 virtual environment.
2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Create a local database and copy `.env.example` to `.env`. Populate the values for your own environment. The application reads configuration from environment variables; this repository intentionally does not include a `.env` loader or production secrets.
4. Export the variables in your shell (or configure them in your development environment).
5. Start the development server:

   ```bash
   python run.py
   ```

6. Visit `http://127.0.0.1:5000` and check `http://127.0.0.1:5000/api/health`.

The Flask development server is for local development only. Use a production WSGI server for deployment.

## Configuration

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session/signing secret; set a unique random value |
| `DB_USER` | Database username |
| `DB_PASSWORD` | Database password |
| `DB_HOST` | Database host (defaults to `localhost`) |
| `DB_NAME` | Database name |
| `ACCESS_MODE` | Access mode; defaults to `public` |
| `OPENROUTER_API_KEY` | Server-side inference provider key |

Never put provider keys, database passwords, session secrets, or production environment files in source control or frontend JavaScript.

## cPanel / Passenger deployment

See [`docs/CPANEL_DEPLOYMENT.md`](docs/CPANEL_DEPLOYMENT.md). The included deployment script is based on the verified Waffler production deployment and expects the hosting account's application directory to be `~/ai-engine` with its Python 3.12 virtual environment at `~/virtualenv/ai-engine/3.12`.

**Back up your existing application and database before adapting or running deployment commands.** The script backs up application files; it does not back up the database. It intentionally does not run schema migrations or `db.create_all()` against an existing production database.

## API overview

- `GET /api/health` — application health response
- `GET /api/models` — configured model catalogue and provider status
- `POST /api/chat` — send a chat message
- `GET /api/conversations` — list conversations associated with the guest token
- `GET /api/conversations/<conversation_id>` — retrieve conversation history

Conversation access uses the `X-Conversation-Token` header. Treat that token as a credential; do not share it or write it to logs.

## Security and privacy

Read [`SECURITY.md`](SECURITY.md). The app stores conversation content in its configured database and sends prompts to the configured model provider for inference. Operators must publish an appropriate privacy notice and configure retention, access, and provider terms for their deployment.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Please open an issue before proposing substantial changes.

## License

The application source code is released under the MIT License; see [`LICENSE`](LICENSE). Waffler and Irish Tech Connect logos, product names, and brand artwork are separately reserved and are not licensed for reuse by the code license; see [`BRAND-ASSETS.md`](BRAND-ASSETS.md).
