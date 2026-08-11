# Campus Placement Portal

A comprehensive full-stack web application designed for managing end-to-end campus placement activities — connecting students, companies, and the placement cell administration in a unified system.

## Key Features

- **Role-Based Authentication & Authorization**: Secure JWT-based auth for Students, Company Representatives, and Placement Cell Admins.
- **Student Profile Management**: Complete student portfolios with academic records, skills, resume uploads, and application histories.
- **Company & Job Management**: Company profiles, job posting creation, eligibility criteria, and job lifecycle management.
- **Application Tracking System**: Streamlined job application submission, status workflows, shortlisting, and candidate tracking.
- **Interview Scheduling**: Interview slot management, scheduling, candidate notification, and feedback recording.
- **Live Real-Time WebSocket Notifications**: Instant push notification dispatching via Socket.IO for application status changes and interview alerts.
- **Dynamic PDF Offer Letter Generator**: Automated ReportLab PDF offer letter generation for candidates selected in placement drives.
- **Admin Dashboard & Data Export Utilities**: Placement cell control center with live platform metrics, placement rate analytics, visual application pipelines, interactive company verification controls, and UTF-8 BOM CSV data export capabilities.

## Tech Stack

| Layer     | Technology                                                        |
|-----------|--------------------------------------------------------------------|
| Frontend  | React.js (Vite), Tailwind CSS, React Router, Socket.IO Client, Axios |
| Backend   | Flask, Flask-SocketIO, ReportLab, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-CORS, Flask-Migrate, Marshmallow |
| Database  | MySQL 8.x / SQLite (testing)                                      |

## API Blueprints & Modules

| Module Blueprint | Base URL | Role Access | Description |
|------------------|----------|-------------|-------------|
| **Auth** | `/api/auth` | Public / Auth | Login, registration, token refresh, current user profile |
| **Students** | `/api/students` | Student / Admin | Profile management, academic details, resume upload |
| **Companies** | `/api/companies` | Company / Admin | Company profiles, verification queue, account activation |
| **Jobs** | `/api/jobs` | All Roles | Job posting creation, search, filtering, eligibility checks |
| **Applications** | `/api/applications` | All Roles | Application submission, status transitions, PDF offer letter downloads |
| **Interviews** | `/api/interviews` | All Roles | Interview slot scheduling, status completion, feedback |
| **Notifications** | `/api/notifications` | All Roles | Real-time WebSocket push notifications, mark as read, admin search |
| **Admin** | `/api/admin` | Admin Only | System-wide statistics, placement analytics, CSV data exports |

## Project Structure

```
campus-placement-portal/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # App factory (create_app + SocketIO init)
│   │   ├── config.py            # Env-driven config classes
│   │   ├── extensions.py        # db, migrate, jwt, cors, ma, socketio instances
│   │   ├── models/               # SQLAlchemy ORM models (User, Student, Company, Job, Application, Interview, Notification)
│   │   ├── routes/               # REST API blueprints (Auth, Student, Company, Job, Application, Interview, Notification, Admin)
│   │   ├── schemas/              # Marshmallow serialization/validation schemas
│   │   ├── socket_events.py     # SocketIO connection & room event handlers
│   │   └── utils/                # Auth decorators, pdf_generator (ReportLab), file handlers, response helpers
│   ├── migrations/               # Flask-Migrate / Alembic database migrations
│   ├── tests/                    # Pytest test suite (399 unit & integration tests)
│   ├── .env.example
│   ├── create_db.sql             # MySQL bootstrap script
│   ├── requirements.txt
│   ├── run.py                    # Local development server entrypoint (socketio.run)
│   └── wsgi.py                   # Production WSGI entrypoint (gunicorn)
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── api/                  # Axios configuration & API endpoint paths
│   │   ├── components/           # Reusable UI components (admin, auth, student, company, jobs, applications, interviews, notifications, tables, forms)
│   │   ├── context/               # React Context providers (AuthContext, etc.)
│   │   ├── hooks/                 # Custom React hooks (useAuth, useSocket, usePagination)
│   │   ├── layouts/               # Dashboard and public page layouts
│   │   ├── pages/                 # Route components (Student, Company, Admin, Auth, Jobs, Applications, Interviews, Notifications)
│   │   ├── routes/                # Protected routes & role-based navigation router
│   │   ├── services/              # API request services (admin, application, auth, company, interview, job, notification, student)
│   │   ├── utils/                 # Helpers and formatters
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

# Create & activate virtual environment
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env            # edit .env with your MySQL & JWT secret credentials

# Create the database & user
mysql -u root -p < create_db.sql

# Run database migrations
flask db upgrade

# Run local development server (HTTP + WebSockets)
python run.py
```

The API & WebSocket server will run at `http://localhost:5000`. A health check endpoint is available at `GET /api/health`.

## Frontend Setup

```bash
cd frontend

# Install npm dependencies
npm install

# Configure environment variables
cp .env.example .env            # adjust VITE_API_BASE_URL if needed

# Run development server
npm run dev
```

The React app will run at `http://localhost:5173`. API requests to `/api/*` are automatically proxied to the Flask backend in development mode.

## Environment Variables

Refer to `backend/.env.example` and `frontend/.env.example` for required configuration options (database URI, JWT secrets, storage paths, API base URLs).

## Running Tests

```bash
cd backend
pytest
```

## Status & Completed Modules

- [x] ✅ **User Authentication & Authorization** (Student / Company / Admin roles)
- [x] ✅ **Student Profile & Resume Management**
- [x] ✅ **Company Profile & Job Posting Workflows**
- [x] ✅ **Job Application & Status Tracking Engine**
- [x] ✅ **Interview Scheduling & Notification Management**
- [x] ✅ **Admin Oversight & Analytics Dashboards**

## License

Proprietary / internal use — update as appropriate for your organization.

