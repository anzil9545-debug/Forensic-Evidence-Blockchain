# Forensic Evidence Using Blockchain

Django application for managing forensic evidence, crime records, court requests, staff assignments, chain of custody, and evidence integrity verification.

## Run locally

On Windows, run `run_project.bat`. It creates a virtual environment if needed, installs dependencies, applies migrations, prepares demo data, and starts the web app.

Or run the commands manually:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_demo_accounts
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

The demo command creates one local account for each role, a demonstration station, and an assigned sample case. It prints newly generated passwords to the terminal once; save them securely. It never resets existing accounts. The admin demo account can also sign in at `/admin/`.

Use `/login/` for Police, Staff, and Court accounts. The login page contains the one set of public registration links for Court, Police, and Staff. New registrations stay inactive until an Admin approves them from **Review Registrations** on the Admin dashboard. Admin can review the applicant's name, username, email, phone, requested role, organization or police station, and request status; passwords are stored as hashes and are never shown to Admin. This local project uses an in-app approval queue and does not send email or SMS codes.

Use `/system-admin/login/` for the separate Admin sign-in page. Admin-only pages redirect to this sign-in page when you are not logged in. After a successful login, the session stays active until you log out.

## Local AI assistant

The **AI Case Insights** page uses Ollama on this computer for neutral case summaries, report drafts, and missing-document checklists. Install Ollama, start its local service, and download a model before generating a draft:

```powershell
ollama pull llama3.2
```

By default the app connects only to `http://127.0.0.1:11434` using `llama3.2`. To select another local model, set `FORENSIC_OLLAMA_MODEL` before starting Django. The app rejects non-local AI endpoints. It sends case descriptions, evidence metadata, and custody notes to Ollama on the same computer; it does not send evidence files. AI results are drafts for human review, never findings of guilt or evidence authenticity.

## Roles

- **Admin:** manage staff, registered police, stations, staff assignments, court requests, and system records.
- **Police:** request an account for a station; after Admin approval, manage crimes and evidence, view assigned staff, and print reports.
- **Staff:** request an account; after Admin approval and case assignment, collect and upload evidence, verify evidence, view custody history, and mark attendance.
- **Court:** request an account; after Admin approval, request evidence, view approved submissions, verify integrity, and print reports.

Evidence downloads require sign-in and role-based access. Evidence file hashes and linked block hashes are integrity controls implemented in this Django application; they are not a public or distributed blockchain network.

The project is configured for local development with SQLite. Use a protected production secret key, appropriate `DEBUG` and `ALLOWED_HOSTS` settings, HTTPS, and a production database before deployment.
