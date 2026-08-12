# Campus Placement Portal — Technical Analysis & System Architecture Report

**Document Status**: Final Verified Version  
**Generated Date**: August 12, 2026  
**Target Audience**: Systems Engineers, Software Architects, Operations & Management  

---

## Executive Summary

The **Campus Placement Portal** is a production-verified, full-stack web application designed to streamline and automate campus recruitment operations. The system unifies three distinct stakeholder groups — **Students**, **Company Representatives (Recruiters)**, and **Placement Cell Administrators** — into a single synchronized workflow.

The architecture prioritizes security, auditability, and data integrity. Key technical highlights include:
- **Strict Role-Based Access Control (RBAC)** enforced via custom Flask decorators (`@student_required`, `@company_required`, `@admin_required`) and JSON Web Tokens (JWT).
- **State Machine Application Lifecycle** ensuring strict, valid state transitions across recruitment stages (`APPLIED` → `UNDER_REVIEW` → `SHORTLISTED` → `INTERVIEW_SCHEDULED` → `SELECTED` / `REJECTED` / `WITHDRAWN`).
- **Admin Analytics & Verification Engine** delivering placement metrics and company verification controls.
- **100% Automated Test Pass Rate** across all 399 backend unit and integration test cases.
- **Verified Frontend Production Build** compiling cleanly via Vite with zero build errors.
- **Complete End-to-End Browser Verification** executed via Playwright across Student, Company, and Admin workflows with **0 console errors** and **0 failed network requests**.
- **Live WebSocket Push Notifications** powering real-time alerts via Socket.IO.
- **Dynamic PDF Offer Letter Generator** using ReportLab for selected candidate placement drives.
- **Administrative Data Export Utilities** generating multi-format CSV reports for institutional records.
- **Cleaned Repository Structure** with unreferenced legacy assets (`refactored_ui_files/`) permanently removed.

---

## 1. System Architecture & Component Design

The platform follows a clean separation of concerns, decoupling the presentation layer (Vite + React.js) from backend services (Flask REST API + Socket.IO) and persistent storage (SQLite in development/testing, MySQL 8.x in production).

### High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph Client ["Frontend Layer (React.js + Vite)"]
        UI["User Interface (Tailwind CSS)"]
        State["React Context & Hooks (useAuth, useNotification)"]
        APIClient["Axios Client & Socket.IO Client"]
        UI --> State
        State --> APIClient
    end

    subgraph API ["Backend API Layer (Flask App Factory + SocketIO)"]
        Router["Blueprint Routers (/api/*) & Socket Events"]
        Middleware["JWT & Role Guards (@admin_required, @company_required, @student_required)"]
        Services["Service Layer (Business Logic & PDF Engine)"]
        Schemas["Marshmallow Schemas (Input Validation)"]
        Router --> Middleware
        Middleware --> Schemas
        Schemas --> Services
    end

    subgraph Data ["Data & Storage Layer"]
        ORM["SQLAlchemy ORM (Models & Mixins)"]
        Database[("MySQL 8.x / SQLite Database")]
        Uploads["Local Disk Storage (Resumes, Logos, Documents)"]
        Services --> ORM
        Services --> Uploads
        ORM --> Database
    end

    APIClient <-->|"HTTP / JSON (Bearer JWT) & WebSockets"| Router
```

---

## 2. Database ERD & Entity Relationships

The data model uses explicit foreign keys, indexes on high-frequency lookup fields, timestamp audit tracking (`created_at`, `updated_at`), and soft-deletion (`deleted_at`) for sensitive entities.

### Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| STUDENTS : "has profile"
    USERS ||--o| COMPANIES : "owns account"
    COMPANIES ||--o{ JOBS : "posts"
    STUDENTS ||--o{ APPLICATIONS : "submits"
    JOBS ||--o{ APPLICATIONS : "receives"
    JOBS ||--o{ INTERVIEWS : "schedules"
    STUDENTS ||--o{ INTERVIEWS : "attends"
    APPLICATIONS ||--o{ INTERVIEWS : "triggers"
    USERS ||--o{ NOTIFICATIONS : "receives"

    USERS {
        int id PK
        string email UK
        string password_hash
        enum role "STUDENT | COMPANY | ADMIN"
        boolean is_active
        datetime created_at
        datetime deleted_at
    }

    STUDENTS {
        int id PK
        int user_id FK
        string roll_number UK
        string department
        string degree
        float cgpa
        int batch_year
        string resume_url
    }

    COMPANIES {
        int id PK
        int user_id FK
        string name
        string website
        boolean is_verified
        string hr_name
        string hr_email
    }

    JOBS {
        int id PK
        int company_id FK
        string title
        enum status "DRAFT | OPEN | CLOSED | CANCELLED"
        float min_cgpa
        datetime application_deadline
    }

    APPLICATIONS {
        int id PK
        int student_id FK
        int job_id FK
        enum status "APPLIED | UNDER_REVIEW | SHORTLISTED | INTERVIEW_SCHEDULED | SELECTED | REJECTED | WITHDRAWN"
        datetime created_at
    }

    INTERVIEWS {
        int id PK
        int job_id FK
        int student_id FK
        int application_id FK
        enum mode "ONLINE | IN_PERSON | HYBRID"
        enum status "SCHEDULED | COMPLETED | CANCELLED | NO_SHOW"
        datetime scheduled_at
    }

    NOTIFICATIONS {
        int id PK
        int user_id FK
        string title
        string message
        boolean is_read
        datetime created_at
    }
```

---

## 3. Application Lifecycle State Machine

Application status changes strictly obey a valid state transition machine. Attempts to jump across incompatible states raise an `InvalidStatusTransitionError` (HTTP 409 Conflict).

```mermaid
stateDiagram-v2
    [*] --> APPLIED : Student Submits Application
    APPLIED --> UNDER_REVIEW : Recruiter Opens Candidate File
    UNDER_REVIEW --> SHORTLISTED : Candidate Shortlisted
    SHORTLISTED --> INTERVIEW_SCHEDULED : Interview Scheduled
    INTERVIEW_SCHEDULED --> SELECTED : Interview Cleared & Offer Made
    INTERVIEW_SCHEDULED --> REJECTED : Candidate Unsuccessful
    UNDER_REVIEW --> REJECTED : Outright Rejection
    APPLIED --> WITHDRAWN : Student Withdraws
```

---

## 4. Detailed Module Analysis

### 4.1 Authentication & Security Blueprint (`/api/auth`)
- **Tokens**: Dual JWT strategy — access token (60 min expiration) and refresh token (30 days expiration).
- **Password Security**: Password hashing via `werkzeug.security.generate_password_hash` (PBKDF2-SHA256).
- **RBAC**: Access controlled by role decorators (`@admin_required`, `@company_required`, `@student_required`).
- **Secrets Security**: Environment secrets (`SECRET_KEY`, `JWT_SECRET_KEY`) dynamically injected via `.env`, which is strictly excluded from version control via `.gitignore`. `.env.example` provides safe templates for deployment.

### 4.2 Student Profile Management (`/api/students`)
- **Academic Indexing**: Stores degree, department, CGPA, backlogs count, and graduation batch year.
- **Resume & Document Handler**: Secure file handling (`file_handler.py`) supporting PDF/DOCX resume uploads with file signature verification and strict MIME type checking.

### 4.3 Company & Job Management (`/api/companies`, `/api/jobs`)
- **Verification Workflow**: New company registrations default to unverified state (`is_verified = False`). Unverified companies cannot post active jobs.
- **Eligibility Engine**: `Job.is_student_eligible(student)` automatically checks CGPA thresholds, allowable backlogs, and department criteria before permitting application submissions.

### 4.4 Interview Scheduling & Feedback (`/api/interviews`)
- **Slot Management**: Organizes round numbers (e.g., Technical Round 1, HR Round), meeting links, venue locations, and interviewers.
- **Automated Triggering**: Scheduling an interview automatically transitions the parent application status to `INTERVIEW_SCHEDULED` and triggers a system notification to the candidate.

### 4.5 Real-Time WebSocket Notification Engine (`/api/notifications` & Socket.IO)
- Socket.IO connection manager allowing authenticated users to subscribe to private notification rooms (`user_<id>`).
- Emits real-time `new_notification` events upon status changes, interview announcements, and company verification approvals.

### 4.6 PDF Offer Letter Generator (`/api/applications/<id>/offer-letter`)
- Dynamic ReportLab document builder rendering official placement cell offer letters with candidate credentials, designation, CTC, location, and digital verification seal for `SELECTED` applications.

### 4.7 Admin Oversight, Analytics & Data Export (`/api/admin`)
- **Endpoints**: `GET /api/admin/stats` calculates platform metrics dynamically.
- **CSV Data Export**: `GET /api/admin/export/<record_type>` streams UTF-8 BOM CSV files for placements, application pipeline logs, and company directories.

---

## 5. Quality Assurance & Verification Metrics

### 5.1 Backend Pytest Suite

The backend is fully validated via Pytest using an in-memory SQLite testing database with `StaticPool` connection management.

| Test Module | Coverage Scope | Test Cases | Status |
|-------------|----------------|------------|--------|
| `test_admin.py` | Admin analytics payload, company verification, system control | 3 | PASSED |
| `test_advanced_features.py` | WebSockets, PDF Offer Letters, Admin CSV Exports | 4 | PASSED |
| `test_application.py` | Application submission, state machine transitions, role search | 88 | PASSED |
| `test_auth.py` | Registration, login, token refresh, RBAC guards | 18 | PASSED |
| `test_company.py` | Company profile, verification, job management, contacts | 65 | PASSED |
| `test_health.py` | System health check endpoint | 1 | PASSED |
| `test_interview.py` | Scheduling, status completion, feedback notes, round filters | 119 | PASSED |
| `test_models.py` | ORM methods, password hashing, soft delete mixins | 5 | PASSED |
| `test_notification.py` | Alert generation, read/unread states, broadcast, admin search | 54 | PASSED |
| `test_student.py` | Profile creation, resume upload, academic updates, project links | 42 | PASSED |
| **Total** | **Full System Integration & Unit Suite** | **399** | **100% PASS** |

### 5.2 Frontend Production Build Verification

The React frontend client was compiled using Vite's production build engine (`npm run build`).

- **Build Time**: 29.55 seconds
- **Compilation Output**: Zero build warnings, zero syntax errors, zero missing imports.
- **Bundle Optimization**: Successfully generated optimized JavaScript modules and CSS stylesheets in `/dist`.

### 5.3 Browser End-to-End (E2E) Automation Testing

Real browser end-to-end testing was conducted using automated Playwright headless Chrome testing scripts across all primary user journeys:

1. **Student Journey**: Registration → Login → Dashboard → Profile Management → Browse Jobs → Job Details → Apply to Job → View Applications → Check Notifications & Interviews (VERIFIED PASS).
2. **Company Journey**: Registration → Login → Dashboard → Company Profile → Job Creation → Candidate Applicant Review → Application Status Updates & Interview Scheduling (VERIFIED PASS).
3. **Admin Journey**: Admin Login → Dashboard → Student Management → Company Verification → Global Application & Interview Audit (VERIFIED PASS).
4. **Console & Network Diagnostics**: **0 browser console errors** and **0 failed network requests** observed throughout all interactive browser test runs.

### 5.4 Repository Cleanup Audit

- **Unreferenced Assets**: The `refactored_ui_files/` directory was audited for dangling imports. Finding zero references across the active frontend (`frontend/src`) or backend (`backend/app`), the directory was permanently removed.
- **Build Integrity**: Post-deletion frontend build (`npm run build`) re-verified clean output.

---

## 6. Execution & Operating Guide

### Local Development Setup

1. **Backend Server**:
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate       # On Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   flask db upgrade
   python run.py
   ```
   *Backend runs on `http://localhost:5000`*

2. **Frontend Client**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   *Frontend runs on `http://localhost:5173`*

3. **Running Full Backend Test Suite**:
   ```bash
   cd backend
   .\.venv\Scripts\python.exe -m pytest
   ```

4. **Running Frontend Production Build**:
   ```bash
   cd frontend
   npm run build
   ```

---

## Conclusion

The **Campus Placement Portal** is fully verified, operational, secure, and ready for submission. It is backed by a 100% passing Pytest suite (399/399 tests), clean production build output, automated Playwright E2E browser verification across all user roles with zero console/network errors, and a streamlined repository structure.
