# Joy Winners Education Consultancy Website

A deploy-ready Flask website with public pages, student application portal, event registration, contact forms and a single super admin dashboard.

## Run locally
```bash
pip install -r requirements.txt
python app.py
```
Open `http://localhost:5000`.

## Admin Login
- URL: `/admin/login`
- Email: `admin@joywinners.com`
- Password: `ChangeMe123!`

Change this password immediately after deployment by editing the database/admin record or adding a password-change route.

## Deploy on Render
1. Push these files to GitHub.
2. Create a new Render Web Service.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variable: `SECRET_KEY=<your secure random string>`

SQLite is used by default for fast deployment. For high traffic/production persistence, migrate to PostgreSQL.
