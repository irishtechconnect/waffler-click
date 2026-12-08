# Security policy

## Reporting

Please do not publish exploitable vulnerabilities, leaked credentials, guest-session tokens, or private conversation data in public issues. Contact Irish Tech Connect through the contact details on <https://irishtechconnect.com> and include a concise reproduction and impact assessment.

## Deployment security

- Keep `OPENROUTER_API_KEY`, `SECRET_KEY`, and database credentials on the server.
- Do not commit `.env`, production configuration, logs, backups, database dumps, or guest tokens.
- Use HTTPS in production.
- Restrict database access to the application host and least-privilege database account.
- Review model-provider privacy and retention terms before sending user prompts.
- Back up database and application files separately and test restoration.
