# jrba-fullstack-URK23AI1121

Aadukalam Sports Arena - a booking app: customers register, log in, pick a court and a date,
see the free hours, book and cancel; staff can list every booking for a day.
Flask + sqlite3 on the server, plain HTML / CSS / JavaScript in the browser.

**Live link:** _not deployed yet - to be added after deployment_

## How to run

```
python -m venv .venv
.venv\Scripts\activate          (Windows)   or   source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000. On the first start the database `arena.db` is built from
`schema.sql` and `seed.sql`. Delete `arena.db` to reset it to the seed data.

Seed test accounts (test data only): `arun@example.com` / `Arun@2026` (customer),
`nandhini@aadukalam.in` / `Staff@2026` (staff).

## Environment variables

The app reads these three settings from the environment. They are not read from a file;
`.env.example` only lists them. Never commit a real secret.

| Variable | Default | What it does |
|---|---|---|
| `APP_ENV` | `development` | `production` turns on Secure session cookies and makes the app refuse to start with a missing or default `SECRET_KEY`. `/api/health` returns this value in `env`. |
| `SECRET_KEY` | `dev-only-secret` | Signs the login cookie. Must be a long random value in production (`python -c "import secrets; print(secrets.token_hex(32))"`). |
| `DATABASE_PATH` | `arena.db` | Path of the SQLite database file. |

Set them in PowerShell with `$env:APP_ENV="production"; python app.py`, or on Mac/Linux with
`APP_ENV=production python app.py`. Without a `SECRET_KEY`, production stops with
`RuntimeError: SECRET_KEY must be set in production`.
