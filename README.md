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

## API endpoints

All bodies and answers are JSON. Errors look like `{"error": "..."}`, and field problems add `"details"`.

| Method | Path | Who | What it does | Main answers |
|---|---|---|---|---|
| GET | `/` | public | The booking page | 200 |
| GET | `/api/health` | public | `{"status": "ok", "env": ...}` | 200 |
| GET | `/api/courts` | public | Active courts, `?sport=` filters | 200 |
| GET | `/api/courts/<id>` | public | One court | 200, 404 |
| GET | `/api/courts/<id>/slots?date=YYYY-MM-DD` | public | Hours 6 to 21 with `available` true/false | 200, 400, 404 |
| GET | `/api/quote?court_id&date&start_hour&hours` | public | Price breakdown: `lines`, `subtotal`, `gst`, `total` | 200, 400, 404 |
| POST | `/api/auth/register` | public | Create a customer account and log in | 201, 400, 409 |
| POST | `/api/auth/login` | public | Log in (sets the session cookie) | 200, 400, 401 |
| POST | `/api/auth/logout` | public | Log out | 200 |
| GET | `/api/auth/me` | logged in | The current user | 200, 401 |
| POST | `/api/bookings` | logged in | Book a court; the server works out the amount | 201, 400, 404, 409 |
| GET | `/api/bookings/mine` | logged in | My bookings (all statuses) | 200, 401 |
| POST | `/api/bookings/<id>/cancel` | owner or staff | Cancel a booking | 200, 403, 404, 409 |
| GET | `/api/admin/bookings?date=` | staff | Every booking for a day | 200, 401, 403 |

## Pricing rules

1 to 3 hours per booking, open 06:00 to 22:00. An hour that starts at 18:00 or later costs 25% more
(peak). Saturday and Sunday add 100 per hour after the peak step. GST is 18% of the subtotal, rounded
half up to whole rupees.

## Tests

```
python -m pytest -v
node --test tests/quote.test.js
```

The tests use their own database (`test_arena.db`), never `arena.db`. The six quote bugs and their
tests are in [BUGS.md](BUGS.md).
