# Campus Placement Portal

A full-stack web application for managing campus placements — connecting
students, companies, and the placement cell. This repository currently
contains **project scaffolding only** (folder structure, tooling, and
configuration). Feature development (auth, student/company/job/application
modules) comes next.

## Tech Stack

| Layer     | Technology                                                        |
|-----------|--------------------------------------------------------------------|
| Frontend  | React.js (Vite), Tailwind CSS, React Router, Axios                |
| Backend   | Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, Flask-Migrate |
| Database  | MySQL 8.x                                                          |

## Project Structure

```
campus-placement-portal/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # App factory (create_app)
│   │   ├── config.py            # Env-driven config classes
│   │   ├── extensions.py        # db, migrate, jwt, cors, ma instances
│   │   ├── models/               # SQLAlchemy models (empty for now)
│   │   ├── routes/               # Blueprints (empty for now)
│   │   ├── schemas/              # Marshmallow schemas (empty for now)
│   │   └── utils/                # Shared helpers (empty for now)
│   ├── migrations/               # Flask-Migrate/Alembic scripts
│   ├── tests/                    # Pytest suite
│   ├── .env.example
│   ├── create_db.sql             # MySQL bootstrap script
│   ├── requirements.txt
│   ├── run.py                    # Local dev entrypoint
│   └── wsgi.py                   # Production entrypoint (gunicorn)
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/axios.js          # Preconfigured Axios instance
│   │   ├── components/           # Reusable UI components (empty for now)
│   │   ├── context/               # React context providers (empty for now)
│   │   ├── hooks/                 # Custom hooks (empty for now)
│   │   ├── pages/                 # Route-level pages (empty for now)
│   │   ├── routes/                # Route guards/definitions (empty for now)
│   │   ├── utils/                 # Frontend helpers (empty for now)
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.js
│   └── vite.config.js
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- MySQL 8.x running locally or accessible remotely

## Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env            # then edit .env with real secrets/credentials

# Create the database + app user (edit credentials in create_db.sql first)
mysql -u root -p < create_db.sql

# Run the dev server
python run.py
```

The API will be available at `http://localhost:5000`. A health check is
available at `GET /api/health`.

Once models exist, initialize migrations:

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

## Frontend Setup

```bash
cd frontend
npm install

cp .env.example .env            # adjust VITE_API_BASE_URL if needed

npm run dev
```

The app will be available at `http://localhost:5173`. In development, API
requests to `/api/*` are proxied to the Flask backend (see `vite.config.js`).

## Environment Variables

See `backend/.env.example` and `frontend/.env.example` for the full list of
required variables. Never commit real `.env` files — they are already
excluded via `.gitignore`.

## Running Tests (Backend)

```bash
cd backend
pytest
```

## Roadmap (Not Yet Implemented)

- [ ] User authentication (student / company / placement-cell admin roles)
- [ ] Student profile & resume management
- [ ] Company & job posting management
- [ ] Job application workflow & status tracking
- [ ] Admin dashboard & analytics
- [ ] Notifications

## License

Proprietary / internal use — update as appropriate for your organization.
