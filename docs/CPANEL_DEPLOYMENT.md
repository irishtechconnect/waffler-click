# cPanel / Passenger deployment

This document describes the deployment shape used by Waffler.Click on cPanel shared hosting. Review the script and adapt paths for your own account before using it.

## Expected production layout

```text
~/ai-engine/
├── app/
├── backups/
├── logs/
├── models/
├── public/
├── tmp/
├── passenger_wsgi.py
├── wsgi.py
└── requirements.txt
```

The hosting Python application uses Python 3.12 and Passenger. The production environment variables are configured through the hosting control panel, not stored in this repository.

## Before deployment

- Back up the application and database independently.
- Confirm the Python application root and Passenger startup file.
- Configure `SECRET_KEY`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_NAME`, `ACCESS_MODE`, and `OPENROUTER_API_KEY` in the host's environment settings.
- Install dependencies from `requirements.txt` in the application's virtual environment.
- Review `deploy/cpanel/deploy_waffler.sh` and confirm its target path and Python interpreter match your account.

## Deploy

From the hosting SSH terminal, execute the reviewed script from its extracted release directory. It creates a timestamped application backup under `~/ai-engine/backups/`, copies the allowlisted app files, validates Python 3.12 syntax and expected Waffler markers, and signals Passenger only after validation.

The script does **not** create a database backup, migrate schema, update requirements, alter environment variables, or change DNS/domain configuration. Make database backups and schema changes a separate, deliberate operation.

## Rollback

The script's error handler retains the original app backup and the failed deployment for diagnosis, restores the original app tree, and signals Passenger. If the automatic restore itself reports an error, inspect the backup directory and restore manually from the untouched `app/` backup.
