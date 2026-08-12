# Campus Placement Portal — Complete Working Guide

## 1. Project Overview

The **Campus Placement Portal** is a web application engineered to manage and automate higher education recruitment operations. In academic institutions, campus recruitment involves continuous coordination between students seeking employment, companies posting jobs, and placement office administrators overseeing eligibility, compliance, and offer processes. 

### Core Problems Solved
1. **Manual Application Overhead**: Eliminates paper resumes and uncoordinated email submissions by providing centralized digital job applications.
2. **Eligibility Compliance**: Automates CGPA, department, backlog, and batch year eligibility verification so students can only apply to jobs for which they qualify.
3. **Multi-Stage Application Tracking**: Replaces opaque recruitment drives with a state-machine-driven lifecycle (`APPLIED` → `UNDER_REVIEW` → `SHORTLISTED` → `INTERVIEW_SCHEDULED` → `SELECTED` / `REJECTED` / `WITHDRAWN`).
4. **Role Isolation**: Provides tailored, role-segregated user interfaces for three key stakeholder groups.

### Primary User Roles
* **Student**: Registers academic profile, uploads resume (PDF/DOCX), browses eligible job postings, submits applications, tracks multi-round interview schedules, receives placement notifications, and downloads official PDF offer letters upon selection.
* **Company Representative (Recruiter)**: Registers corporate profile, waits for admin verification, posts job vacancies with specific eligibility criteria, reviews candidate applications, updates candidate progress, schedules interviews, and submits candidate feedback.
* **Placement Admin**: Verifies company accounts, manages student records, audits global application pipelines, oversees interview drives, monitors placement statistics, and exports placement data in CSV formats.

---

## 2. Technology Stack

| Technology | Category | Why Used in This Project | Location in Project |
| :--- | :--- | :--- | :--- |
| **React (v18)** | Frontend Framework | Declarative UI rendering, component reusability, efficient virtual DOM updates | `frontend/src/` |
| **Vite** | Build Tool / Dev Server | Fast hot module replacement (HMR) and optimized production asset bundling | `frontend/vite.config.js` |
| **JavaScript / JSX** | Language | Native browser compatibility and expressive UI markup | `frontend/src/**/*.jsx` |
| **React Router (v6)** | Client Routing | Declarative single-page application (SPA) navigation and role-based route protection | `frontend/src/App.jsx`, `frontend/src/routes/` |
| **Axios** | HTTP Client | Promise-based HTTP client with global interceptors for JWT Bearer header injection and token refresh | `frontend/src/api/axios.js` |
| **React Hook Form** | Form Management | High-performance form state management with minimal re-renders | `frontend/src/pages/**/*.jsx` |
| **Zod** | Client Validation | Type-safe schema validation integrated with React Hook Form resolvers | `frontend/src/utils/validation.js` |
| **Tailwind CSS** | Styling | Utility-first CSS framework for responsive layouts and modern design components | `frontend/src/index.css`, `frontend/tailwind.config.js` |
| **Flask (v3.0)** | Backend Framework | Lightweight, modular Python web framework following the Application Factory pattern | `backend/app/__init__.py`, `backend/run.py` |
| **Flask REST API (Blueprints)** | API Layer | Modular URL routing separating domain logic (`/api/auth`, `/api/students`, `/api/jobs`, etc.) | `backend/app/routes/` |
| **SQLAlchemy (v2.0)** | Database ORM | Pythonic database interaction using object-relational mapping, relationship management, and mixins | `backend/app/models/`, `backend/app/extensions.py` |
| **Marshmallow** | Backend Validation | Serialization, deserialization, and strict input schema validation with custom error handling | `backend/app/schemas/` |
| **Flask-JWT-Extended** | Authentication | Secure JSON Web Token issuance, dual token (access/refresh) lifecycle, and header verification | `backend/app/routes/auth_routes.py`, `backend/app/utils/decorators.py` |
| **MySQL / SQLite** | Database Engine | Dual database support: SQLite for local execution/testing and MySQL 8.x for production deployments | `backend/app/config.py`, `backend/.env` |
| **Pytest** | Backend Testing | Comprehensive automated unit and integration testing suite | `backend/tests/` |
| **Playwright** | E2E Testing | Automated browser testing validating end-to-end user workflows across real browser contexts | Playwright automation scripts |
| **Flask-SocketIO / Socket.IO Client** | WebSockets | Real-time WebSocket event emission for push notifications (`new_notification`) | `backend/app/socket_events.py`, `frontend/src/context/NotificationContext.jsx` |

---

## 3. Overall System Architecture

The portal is structured as a decoupled Single Page Application (SPA) communicating with a stateless REST API backend over HTTP/JSON, supplemented by WebSocket channels for instant notifications.

```mermaid
flowchart TD
    User([User Browser])
    
    subgraph Frontend ["React SPA (Port 5173)"]
        UI[React UI Components]
        Form[React Hook Form + Zod]
        State[React Context - Auth & Notification]
        AxiosClient[Axios HTTP Client]
        SocketClient[Socket.IO Client]
        
        UI --> Form
        UI --> State
        State --> AxiosClient
        State --> SocketClient
    end

    subgraph Backend ["Flask REST API (Port 5000)"]
        Router[Blueprint Routers - /api/*]
        AuthGuard[JWT & RBAC Guards]
        SchemaVal[Marshmallow Schemas]
        ServiceLayer[Business Service Layer]
        PDFEngine[ReportLab PDF Engine]
        SocketServer[Flask-SocketIO Engine]
        
        Router --> AuthGuard
        AuthGuard --> SchemaVal
        SchemaVal --> ServiceLayer
        ServiceLayer --> PDFEngine
        ServiceLayer --> SocketServer
    end

    subgraph Storage ["Persistence Layer"]
        ORM[SQLAlchemy ORM]
        DB[(MySQL / SQLite Database)]
        DiskStorage[Local Disk - Resumes & Logos]
        
        ServiceLayer --> ORM
        ServiceLayer --> DiskStorage
        ORM --> DB
    end

    User <--> UI
    AxiosClient <-->|"HTTP / REST API (JSON + Bearer JWT)"| Router
    SocketClient <-->|"WebSocket (Events)"| SocketServer
```

---

## 4. Project Folder Structure

```text
campus-placement-portal/
├── backend/
│   ├── app/
│   │   ├── models/            # SQLAlchemy database models & mixins
│   │   ├── routes/            # Blueprint API route controllers
│   │   ├── schemas/           # Marshmallow validation schemas
│   │   ├── services/          # Business logic implementation
│   │   ├── utils/             # Helper utilities, decorators, file handlers
│   │   ├── config.py          # Development, Testing, Production configurations
│   │   ├── extensions.py      # SQLAlchemy, JWT, Marshmallow, SocketIO init
│   │   └── socket_events.py   # WebSocket event handlers
│   ├── tests/                 # Complete Pytest test suite (399 tests)
│   ├── .env                   # Local environment variables (ignored by git)
│   ├── .env.example           # Safe environment variable template
│   ├── requirements.txt       # Python dependencies
│   └── run.py                 # Application startup script
├── frontend/
│   ├── src/
│   │   ├── api/               # Axios client instance and API endpoint constants
│   │   ├── components/        # Reusable UI components (Navbar, Modals, Cards)
│   │   ├── context/           # React Context (AuthContext, NotificationContext)
│   │   ├── layouts/           # Layout wrappers (MainLayout, AuthLayout)
│   │   ├── pages/             # Page components by domain (Student, Company, Admin)
│   │   ├── routes/            # ProtectedRoute and RoleRoute guards
│   │   ├── services/          # API service caller functions
│   │   ├── styles/            # CSS assets
│   │   ├── utils/             # Formatting helpers and validation schemas
│   │   ├── App.jsx            # Main app router configuration
│   │   └── index.css          # Tailwind CSS directives
│   ├── package.json           # Frontend Node dependencies
│   └── vite.config.js         # Vite configuration
├── CAMPUS_PLACEMENT_PORTAL_WORKING_GUIDE.md
├── PROJECT_ANALYSIS_REPORT.md
└── README.md
```

### Purpose of Key Folders

#### Frontend (`frontend/src/`)
* **`components/`**: Reusable UI elements such as `Navbar.jsx`, `Sidebar.jsx`, `Modal.jsx`, `JobCard.jsx`, and `StatusBadge.jsx`.
* **`pages/`**: View components organized by role (`auth/`, `student/`, `company/`, `admin/`).
* **`layouts/`**: Wrappers defining shared page skeletons with navigation bars and sidebars (`DashboardLayout.jsx`).
* **`routes/`**: Route restriction wrappers (`ProtectedRoute.jsx`, `RoleRoute.jsx`).
* **`context/`**: Global state providers (`AuthContext.jsx` managing JWT tokens/user profile, `NotificationContext.jsx` managing real-time notifications).
* **`services/`**: Modular API integration modules (`authService.js`, `studentService.js`, `jobService.js`, `applicationService.js`, `interviewService.js`, `adminService.js`).
* **`api/`**: Centralized Axios client (`axios.js`) containing interceptors for token attachment and automatic refresh.

#### Backend (`backend/app/`)
* **`models/`**: SQLAlchemy ORM definitions (`user.py`, `student.py`, `company.py`, `job.py`, `application.py`, `interview.py`, `notification.py`, `mixins.py`).
* **`routes/`**: Flask Blueprint HTTP controllers (`auth_routes.py`, `student_routes.py`, `company_routes.py`, `job_routes.py`, `application_routes.py`, `interview_routes.py`, `notification_routes.py`, `admin_routes.py`).
* **`schemas/`**: Marshmallow validation schemas enforcing request data payloads and query parameters (`auth_schemas.py`, `student_schemas.py`, `job_schemas.py`, etc.).
* **`services/`**: Business logic encapsulation decoupling HTTP controllers from database operations (`auth_service.py`, `student_service.py`, `application_service.py`, `pdf_service.py`, etc.).
* **`utils/`**: Shared functions including authentication decorators (`decorators.py`), error definitions (`errors.py`), and file upload handlers (`file_handler.py`).

---

## 5. Frontend Architecture

The frontend is built as a single-page application where React initializes at `main.jsx` and mounts `App.jsx`.

```mermaid
flowchart TD
    IndexHTML[index.html] --> MainJSX[main.jsx]
    MainJSX --> AuthProv[AuthContextProvider]
    AuthProv --> NotifProv[NotificationContextProvider]
    NotifProv --> AppRouter[App.jsx Router]
    
    AppRouter --> PublicRoute[Public Routes - Login / Register]
    AppRouter --> ProtRoute[ProtectedRoute Guard]
    
    ProtRoute --> StudentRole[RoleRoute: STUDENT]
    ProtRoute --> CompanyRole[RoleRoute: COMPANY]
    ProtRoute --> AdminRole[RoleRoute: ADMIN]
    
    StudentRole --> StudentDash[Student Dashboard & Pages]
    CompanyRole --> CompanyDash[Company Dashboard & Pages]
    AdminRole --> AdminDash[Admin Dashboard & Pages]
```

### Key Mechanisms
1. **Authentication State**: Managed inside `AuthContext.jsx`. Upon application launch, `AuthContext` reads the stored JWT access token from `localStorage`. If valid, it fetches `/api/auth/me` to populate user state.
2. **Protected & Role-Based Routes**:
   * `ProtectedRoute.jsx`: Checks if user is authenticated. Redirects to `/login` if unauthenticated.
   * `RoleRoute.jsx`: Checks if `user.role` matches allowed roles (e.g., `STUDENT`). Redirects unauthorized roles to their respective home dashboard.
3. **Form Validation**: Uses React Hook Form coupled with Zod schemas in `utils/validation.js`. Input errors display dynamically under form fields.
4. **API Requests**: Services invoke the customized Axios instance in `api/axios.js`.
5. **Error Display**: Global API error responses are standardized. Backend error envelopes (`{ success: false, error: { message, details } }`) are extracted by Axios interceptors and presented using toast alerts or inline form validation messages.

---

## 6. Backend Architecture

The backend follows the Flask Application Factory pattern (`create_app()`). Requests follow a defined multi-tier execution path:

```mermaid
flowchart LR
    ClientReq[HTTP Request] --> Router[Route Controller]
    Router --> AuthGuard[JWT / Role Guard Decorator]
    AuthGuard --> Schema[Marshmallow Schema Validation]
    Schema --> Service[Business Service Layer]
    Service --> Model[SQLAlchemy Model / ORM]
    Model --> DB[(Database)]
    DB --> Model
    Model --> Service
    Service --> ResponseFormat[API Envelope Serializer]
    ResponseFormat --> ClientResp[HTTP JSON Response]
```

### Component Responsibilities & Code Examples
* **Route Controller (`routes/`)**: Extracts request inputs and delegates business logic to services.
  ```python
  @application_bp.route('/', methods=['POST'])
  @jwt_required()
  @student_required
  def create_application_route():
      data = request.get_json()
      validated_data = CreateApplicationSchema().load(data)
      application = create_application(get_current_user_id(), **validated_data)
      return success_response(ApplicationSchema().dump(application), 201)
  ```
* **Schema Validation (`schemas/`)**: Validates type safety, range constraints, and strips unknown fields (`class Meta: unknown = EXCLUDE`).
* **Service Layer (`services/`)**: Executes transactions, enforces domain rules, and triggers side effects (e.g., notifications).
* **Models (`models/`)**: Defines database tables, foreign keys, relationships, and helper methods.

---

## 7. Authentication System

The application uses a dual JSON Web Token (JWT) strategy provided by Flask-JWT-Extended.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant React as React UI (LoginForm)
    participant Axios as Axios Client
    participant API as Flask REST API (/api/auth/login)
    participant AuthServ as Auth Service
    participant DB as Database

    User->>React: Enters email & password
    React->>Axios: Triggers login submission
    Axios->>API: POST /api/auth/login {email, password}
    API->>AuthServ: authenticate_user(email, password)
    AuthServ->>DB: Query User by email
    DB-->>AuthServ: Returns User record
    AuthServ->>AuthServ: verify_password(password, user.password_hash)
    AuthServ->>API: User authenticated successfully
    API->>API: Generate Access Token (60m) & Refresh Token (30d)
    API-->>Axios: HTTP 200 { data: { access_token, refresh_token, user } }
    Axios-->>React: Store tokens in localStorage & update AuthContext state
    React-->>User: Navigate to Role Dashboard
```

### JWT Architecture Details
* **Access Token**: Short-lived (60 minutes). Included in every HTTP request header: `Authorization: Bearer <access_token>`.
* **Refresh Token**: Long-lived (30 days). Used at `/api/auth/refresh` to obtain a new access token without re-entering credentials.
* **Token Attachment**: `frontend/src/api/axios.js` automatically attaches the stored access token via an HTTP request interceptor.
* **Expired Token Handling**: If an API request returns HTTP 401 (Token Expired), Axios response interceptor intercepts the error, calls refresh endpoint, updates `localStorage`, and retries the failed request.

---

## 8. Authorization and RBAC

**Authentication** verifies *who you are* (identity via login). **Authorization** verifies *what you are allowed to do* (permission via role).

### Role Permissions
* **STUDENT**: Can access own profile, browse open jobs, apply to eligible jobs, view own applications, view scheduled interviews, and receive candidate notifications.
* **COMPANY**: Can manage corporate profile, post and manage jobs, view applicants for company jobs, update application statuses, and schedule interviews.
* **ADMIN**: Can view global platform statistics, verify companies, toggle student/company activation, audit all jobs/applications/interviews, and export CSV reports.

```mermaid
flowchart TD
    Req[Incoming HTTP Request] --> JWTCheck{JWT Valid?}
    JWTCheck -- No --> HTTP401[HTTP 401 Unauthorized]
    JWTCheck -- Yes --> RoleCheck{Check User Role}
    
    RoleCheck -->|@student_required| IsStudent{Role == STUDENT?}
    RoleCheck -->|@company_required| IsCompany{Role == COMPANY?}
    RoleCheck -->|@admin_required| IsAdmin{Role == ADMIN?}
    
    IsStudent -- No --> HTTP403[HTTP 403 Forbidden]
    IsCompany -- No --> HTTP403
    IsAdmin -- No --> HTTP403
    
    IsStudent -- Yes --> Execute[Execute Controller & Service]
    IsCompany -- Yes --> Execute
    IsAdmin -- Yes --> Execute
```

### Backend Decorator Implementation
Authorization is strictly enforced in Python using custom Flask route decorators located in `backend/app/utils/decorators.py`:
* `@student_required`: Restricts route access to users with `role == UserRole.STUDENT`.
* `@company_required`: Restricts route access to users with `role == UserRole.COMPANY`.
* `@admin_required`: Restricts route access to users with `role == UserRole.ADMIN`.

---

## 9. Database Architecture

The relational schema is built using SQLAlchemy ORM with explicit foreign key relationships and cascade rules.

```mermaid
erDiagram
    USERS ||--o| STUDENTS : "user_id"
    USERS ||--o| COMPANIES : "user_id"
    COMPANIES ||--o{ JOBS : "company_id"
    STUDENTS ||--o{ APPLICATIONS : "student_id"
    JOBS ||--o{ APPLICATIONS : "job_id"
    JOBS ||--o{ INTERVIEWS : "job_id"
    STUDENTS ||--o{ INTERVIEWS : "student_id"
    APPLICATIONS ||--o{ INTERVIEWS : "application_id"
    USERS ||--o{ NOTIFICATIONS : "user_id"

    USERS {
        int id PK
        string email UK
        string password_hash
        enum role "STUDENT | COMPANY | ADMIN"
        boolean is_active
        boolean is_verified
        string phone
        string profile_picture_url
        datetime last_login_at
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    STUDENTS {
        int id PK
        int user_id FK
        string roll_number UK
        string department
        string degree
        int batch_year
        float cgpa
        int backlogs
        string resume_url
        json skills_list
        string github_url
        string linkedin_url
        string portfolio_url
        json projects_list
        text bio
        boolean is_eligible
        datetime created_at
        datetime updated_at
    }

    COMPANIES {
        int id PK
        int user_id FK
        string name
        string industry
        string website
        text description
        string logo_url
        string address
        string city
        string state
        string country
        string pincode
        boolean is_verified
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    JOBS {
        int id PK
        int company_id FK
        string title
        text description
        text requirements
        enum job_type "FULL_TIME | PART_TIME | INTERNSHIP | CONTRACT"
        string location
        boolean is_remote
        float ctc_min
        float ctc_max
        float min_cgpa
        int max_backlogs
        datetime application_deadline
        enum status "DRAFT | OPEN | CLOSED | CANCELLED"
        json eligible_departments_list
        json eligible_batches_list
        datetime created_at
        datetime updated_at
    }

    APPLICATIONS {
        int id PK
        int student_id FK
        int job_id FK
        text cover_letter
        string resume_url
        enum status "APPLIED | UNDER_REVIEW | SHORTLISTED | INTERVIEW_SCHEDULED | SELECTED | REJECTED | WITHDRAWN"
        text status_notes
        datetime created_at
        datetime updated_at
    }

    INTERVIEWS {
        int id PK
        int job_id FK
        int student_id FK
        int application_id FK
        int round_number
        string round_name
        enum mode "ONLINE | IN_PERSON | HYBRID"
        datetime scheduled_at
        int duration_minutes
        string meeting_link
        string venue
        enum status "SCHEDULED | COMPLETED | CANCELLED | NO_SHOW"
        float score
        text feedback_notes
        string result
        datetime created_at
        datetime updated_at
    }

    NOTIFICATIONS {
        int id PK
        int user_id FK
        string title
        text message
        enum type "SYSTEM | JOB_UPDATE | APPLICATION_UPDATE | INTERVIEW_SCHEDULED | PLACEMENT_OFFER"
        boolean is_read
        int reference_id
        string reference_type
        datetime created_at
    }
```

---

## 10. Student Workflow

The student lifecycle follows an intuitive, multi-step progression:

```mermaid
flowchart TD
    Reg[1. Registration] --> Login[2. Login]
    Login --> Dash[3. Student Dashboard]
    Dash --> Prof[4. Complete Profile & Resume Upload]
    Prof --> Browse[5. Browse Open Jobs]
    Browse --> Detail[6. View Job Details & Eligibility]
    Detail --> Apply[7. Apply for Job]
    Apply --> Track[8. Track Application Pipeline]
    Track --> Interview[9. View Scheduled Interviews]
    Interview --> Offer[10. Placement Selection & PDF Offer Download]
```

### Stage Summary
1. **Registration & Login**: Student creates account with `@uni.edu` email and logs in.
2. **Profile Setup**: Fills roll number, CGPA, backlogs, department, degree, skills, and uploads PDF resume (`POST /api/students/resume`).
3. **Job Discovery**: Navigates to `/jobs` (`GET /api/jobs/`). Eligibility badge checks `min_cgpa`, `max_backlogs`, and `department`.
4. **Application Submission**: Clicks "Apply", submits optional cover letter (`POST /api/applications/`).
5. **Tracking & Offers**: Monitors pipeline (`GET /api/applications/student/applications`). Upon `SELECTED` status, downloads PDF offer letter (`GET /api/applications/<id>/offer-letter`).

---

## 11. Student Registration Flow

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant UI as RegisterPage.jsx
    participant Val as Zod Validation
    participant API as POST /api/auth/register/student
    participant Schema as RegisterStudentSchema
    participant Serv as auth_service.register_student
    participant DB as Database

    Student->>UI: Fills registration form
    UI->>Val: Validate input fields
    Val-->>UI: Form valid
    UI->>API: HTTP POST JSON payload
    API->>Schema: Validate JSON structure
    Schema-->>API: Data validated
    API->>Serv: Register student user & profile
    Serv->>Serv: Hash password (PBKDF2-SHA256)
    Serv->>DB: Insert User & Student rows (Transaction)
    DB-->>Serv: Commit success
    Serv-->>API: Return User & Access Token
    API-->>UI: HTTP 201 Created { data: { access_token, user } }
    UI-->>Student: Redirect to Student Dashboard
```

### Handling Optional Empty Fields
Empty string values sent in optional profile fields (e.g., `bio: ""`, `linkedin_url: ""`) are handled smoothly by Marshmallow schemas configured with `class Meta: unknown = EXCLUDE` and custom string field pre-processing, preventing `422 Unprocessable Entity` validation errors.

---

## 12. Student Job Application Flow

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant UI as JobDetail.jsx
    participant Service as applicationService.js
    participant API as POST /api/applications/
    participant Guard as JWT & @student_required
    participant AppServ as application_service.py
    participant DB as Database

    Student->>UI: Clicks "Apply Now" button
    UI->>Service: applyForJob(jobId, coverLetter)
    Service->>API: POST /api/applications/ { job_id, cover_letter }
    API->>Guard: Verify JWT & role == STUDENT
    Guard-->>API: Authorized
    API->>AppServ: create_application(user_id, job_id, cover_letter)
    AppServ->>DB: Check duplicate application
    AppServ->>DB: Check Job status == OPEN & deadline valid
    AppServ->>DB: Check Student eligibility (CGPA, backlogs, department)
    AppServ->>DB: Insert Application row (Status: APPLIED)
    DB-->>AppServ: Application created (ID: 42)
    AppServ->>API: Return Application data
    API-->>UI: HTTP 201 Created { data: application }
    UI-->>Student: Update UI state to "Applied"
```

---

## 13. Company Workflow

```mermaid
flowchart TD
    CompReg[1. Company Registration] --> AdminVerif{Admin Verifies?}
    AdminVerif -- Pending --> WaitPage[Unverified State Banner]
    AdminVerif -- Verified --> CompLogin[2. Login & Profile Setup]
    CompLogin --> PostJob[3. Post Job Opening - POST /api/jobs/]
    PostJob --> ViewApps[4. View Applicants - GET /api/applications/company/applications]
    ViewApps --> ReviewApp[5. Review Candidate Resume & Details]
    ReviewApp --> StatusUpdate[6. Update Status - SHORTLISTED / REJECTED]
    StatusUpdate --> ScheduleInt[7. Schedule Interview - POST /api/interviews/]
    ScheduleInt --> SubmitFB[8. Complete Interview & Submit Feedback]
```

---

## 14. Admin Workflow

Placement Cell Administrators access system-wide oversight functions:

* **Company Verification**: Reviews unverified company registrations and toggles verification status (`PATCH /api/companies/<id>/verify`).
* **Student & Company Management**: Deactivates accounts violating institutional rules (`PATCH /api/admin/users/<id>/status`).
* **Global Pipeline Audit**: Searches and filters all applications across all companies (`GET /api/applications/`).
* **Analytics Dashboard**: Views live metrics on total students, total companies, active jobs, placement percentage, and average CTC (`GET /api/admin/stats`).
* **CSV Report Exports**: Downloads institutional CSV reports (`GET /api/admin/export/placements`, `GET /api/admin/export/applications`, `GET /api/admin/export/companies`).

---

## 15. Job Management

```mermaid
flowchart LR
    Comp[Company Recruiter] -->|POST /api/jobs/| CreateJob[Create Job Post]
    CreateJob --> SchemaVal[JobSchema Validation]
    SchemaVal --> DBInsert[(Insert Job Row)]
    DBInsert --> Search[GET /api/jobs/]
    
    Student[Student Candidate] --> Search
    Search --> Filter[Filter by Search Query, Department, Job Type, Location]
    Filter --> Display[Render Job Cards with Eligibility Tags]
```

### Eligibility Validation (`Job.is_student_eligible`)
Before creating an application, the backend checks:
1. `student.cgpa >= job.min_cgpa`
2. `student.backlogs <= job.max_backlogs`
3. `student.department in job.eligible_departments_list`
4. `student.batch_year in job.eligible_batches_list`

---

## 16. Application Management Lifecycle

Applications adhere to a strict state machine pattern defined in `backend/app/services/application_service.py`.

```mermaid
stateDiagram-v2
    [*] --> APPLIED : Student Submits Application
    APPLIED --> UNDER_REVIEW : Company/Recruiter Reviews File
    UNDER_REVIEW --> SHORTLISTED : Candidate Shortlisted
    SHORTLISTED --> INTERVIEW_SCHEDULED : Company Schedules Interview
    INTERVIEW_SCHEDULED --> SELECTED : Candidate Clears Interview & Selected
    INTERVIEW_SCHEDULED --> REJECTED : Candidate Unsuccessful in Interview
    UNDER_REVIEW --> REJECTED : Outright Rejection
    APPLIED --> WITHDRAWN : Student Withdraws Application
```

### State Matrix & Allowed Actions
* `APPLIED`: Initial state. Student can withdraw (`WITHDRAWN`). Recruiter can move to `UNDER_REVIEW`.
* `UNDER_REVIEW`: Recruiter can move to `SHORTLISTED` or `REJECTED`.
* `SHORTLISTED`: Recruiter can schedule an interview (`INTERVIEW_SCHEDULED`).
* `INTERVIEW_SCHEDULED`: Recruiter records interview results (`SELECTED` or `REJECTED`).
* `SELECTED`: Terminal placement state. Student can download the official PDF Offer Letter.
* `REJECTED` / `WITHDRAWN`: Terminal closed states.

---

## 17. Interview Management

1. **Scheduling**: Company selects a shortlisted application, submits round number, mode (`ONLINE`/`IN_PERSON`/`HYBRID`), date/time, meeting link (if online), or venue (if in-person) via `POST /api/interviews/`.
2. **Automated Transition**: Scheduling automatically updates parent application status to `INTERVIEW_SCHEDULED`.
3. **Notification Side-Effect**: Generates a system notification for the candidate with scheduled date and access link.
4. **Completion & Feedback**: Recruiter records score (0–100), feedback notes, and outcome (`COMPLETED`/`CANCELLED`) via `POST /api/interviews/<id>/feedback`.

---

## 18. Notification System

Notifications are logged to the database and emitted over WebSockets for real-time delivery.

```mermaid
flowchart TD
    Trigger[Domain Event: Interview Scheduled / Application Status Updated] --> Service[notification_service.create_notification]
    Service --> DBInsert[(Save Notification to Database)]
    Service --> SocketEmit[Socket.IO: emit 'new_notification' to room user_id]
    SocketEmit --> ReactSocket[Frontend Socket.IO Client Listener]
    ReactSocket --> Toast[Display Real-Time Toast Notification & Update Bell Icon Count]
```

---

## 19. Validation and Error Handling

### Standardization & Resolution of the `Validation failed.` Issue
During early development, passing unknown fields or optional empty strings (e.g. `bio: ""` or frontend query params) triggered generic `422 Validation failed.` errors. This was completely resolved by:
1. Configuring Marshmallow schemas with `class Meta: unknown = EXCLUDE` to strip extraneous fields cleanly.
2. Adding `@pre_load` sanitizers to map alias parameters (such as `salary_min` / `salary_max` to `ctc_min` / `ctc_max`).
3. Standardizing backend error payloads into a predictable JSON envelope.

### HTTP Status Code Guide
* `200 OK`: Request succeeded.
* `201 Created`: Resource successfully created.
* `400 Bad Request`: Malformed JSON or invalid parameters.
* `401 Unauthorized`: Missing, expired, or invalid JWT token.
* `403 Forbidden`: Authenticated user lacks required role permissions.
* `404 Not Found`: Requested resource does not exist.
* `422 Unprocessable Entity`: Input payload failed schema validation rules.
* `500 Internal Server Error`: Unhandled server exception.

---

## 20. Important API Endpoints

| Method | Endpoint | Purpose | Allowed Role |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register/student` | Register a new student user & profile | Public |
| `POST` | `/api/auth/register/company` | Register a new company user & profile | Public |
| `POST` | `/api/auth/login` | Authenticate user & return JWT tokens | Public |
| `POST` | `/api/auth/refresh` | Refresh expired access token | Authenticated |
| `GET` | `/api/auth/me` | Fetch current user profile | Authenticated |
| `GET` | `/api/students/profile` | Get current student profile | Student |
| `PUT` | `/api/students/profile` | Update student profile details | Student |
| `POST` | `/api/students/resume` | Upload PDF/DOCX resume file | Student |
| `GET` | `/api/companies/profile` | Get current company profile | Company |
| `PUT` | `/api/companies/profile` | Update company profile details | Company |
| `GET` | `/api/jobs/` | Browse & search job listings | Public / Student |
| `POST` | `/api/jobs/` | Create a new job vacancy | Company |
| `GET` | `/api/jobs/<id>` | View single job details | Public / Student |
| `POST` | `/api/applications/` | Submit application for a job | Student |
| `GET` | `/api/applications/student/applications` | List current student's applications | Student |
| `GET` | `/api/applications/company/applications` | List applicants for company's jobs | Company |
| `PATCH` | `/api/applications/<id>` | Update application status | Company |
| `GET` | `/api/applications/<id>/offer-letter` | Download generated PDF offer letter | Student / Admin |
| `POST` | `/api/interviews/` | Schedule an interview round | Company |
| `GET` | `/api/interviews/student/interviews` | List student's scheduled interviews | Student |
| `POST` | `/api/interviews/<id>/feedback` | Submit interview score & feedback | Company |
| `GET` | `/api/notifications/` | Get user notifications | Authenticated |
| `PATCH` | `/api/notifications/<id>/read` | Mark notification as read | Authenticated |
| `GET` | `/api/admin/stats` | Fetch system-wide placement analytics | Admin |
| `PATCH` | `/api/companies/<id>/verify` | Verify or reject company registration | Admin |
| `GET` | `/api/admin/export/<type>` | Stream CSV reports (placements/companies) | Admin |

---

## 21. Complete Example Request Flow: "Student Applies for a Job"

```text
1. Browser (User Action)
   - Student clicks "Confirm Application" on JobDetail.jsx modal.

2. React UI (JobDetail.jsx)
   - Triggers handleSubmit(). Invokes applicationService.applyForJob(jobId, coverLetter).

3. Axios Interceptor (api/axios.js)
   - Intercepts outgoing request. Reads access_token from localStorage.
   - Appends Header: "Authorization: Bearer eyJhbGciOi..."
   - Dispatches HTTP POST to http://localhost:5000/api/applications/

4. Flask Blueprint Router (app/routes/application_routes.py)
   - Matches POST /api/applications/ route handler.

5. Security Guard Decorators (app/utils/decorators.py)
   - @jwt_required(): Decodes JWT, verifies signature & expiration. Extracts user identity.
   - @student_required: Reads user role. Confirms role == "STUDENT".

6. Schema Validation (app/schemas/application_schemas.py)
   - CreateApplicationSchema().load(data) validates job_id is integer and cover_letter is string.

7. Service Layer (app/services/application_service.py)
   - Executes create_application(user_id, job_id, cover_letter).
   - Queries Student profile by user_id.
   - Queries Job record by job_id. Checks status == OPEN.
   - Evaluates Job.is_student_eligible(student). Confirms CGPA and department match.
   - Verifies no existing application exists for (student_id, job_id).

8. SQLAlchemy ORM & Database (app/models/application.py)
   - Instantiates Application(student_id=s.id, job_id=j.id, status=APPLIED).
   - Executes db.session.add(app) and db.session.commit().
   - Saves row to applications table.

9. JSON Response Construction
   - Serializes Application object via ApplicationSchema().dump(app).
   - Returns HTTP 201 Created JSON Envelope:
     { "success": true, "data": { "id": 42, "status": "APPLIED", ... } }

10. React UI Update
    - Axios receives 201 response. Promise resolves.
    - JobDetail.jsx updates button state to "Applied". Displays success notification toast.
```

---

## 22. Security

* **JWT Authentication**: Signed JSON Web Tokens with secret key encryption (`JWT_SECRET_KEY`).
* **Password Hashing**: Passwords stored as PBKDF2-SHA256 hashes generated via `werkzeug.security`. Passwords are never stored in plaintext.
* **Role-Based Access Control**: Route endpoints protected by backend role decorators.
* **Schema Validation & Sanitization**: Marshmallow schemas strip unauthorized input fields (`EXCLUDE`).
* **File Upload Security**: `file_handler.py` enforces filename sanitization via `secure_filename`, validates file size limits, and checks MIME extensions (`.pdf`, `.docx`, `.png`, `.jpg`).
* **CORS Protection**: Flask-CORS configured to allow requests strictly from authorized frontend origins (`http://localhost:5173`).
* **Secrets Management**: Sensitive parameters (`SECRET_KEY`, `JWT_SECRET_KEY`) stored in `.env` and excluded from git repositories via `.gitignore`.

---

## 23. Testing

The application has been verified across both backend unit/integration tests and automated browser end-to-end tests.

### Backend Pytest Results
```text
================ 399 passed, 452 warnings in 753.20s (0:12:33) ================
```
* **Total Collected Tests**: 399
* **Passed**: 399
* **Failed**: 0
* **Errors**: 0
* **Skipped**: 0
* **Pass Rate**: **100% PASS**

### Playwright E2E Browser Testing Results
* **Student Workflow**: PASS (Registration, Login, Profile Edit, Resume Upload, Job Search, Application, Tracking)
* **Company Workflow**: PASS (Registration, Login, Profile Edit, Job Post, Applicant Review, Status Update, Interview Schedule)
* **Admin Workflow**: PASS (Admin Login, Student Audit, Company Verification, Job Management, Analytics Stats)
* **Browser Console Errors**: **0**
* **Failed Network Requests**: **0**

---

## 24. Complete End-to-End System Flow

```mermaid
flowchart TD
    subgraph Users ["User Roles"]
        StudentUser[Student]
        CompanyUser[Company Recruiter]
        AdminUser[Placement Admin]
    end

    subgraph Frontend ["React SPA Presentation Layer"]
        UIComponents[React Components & Pages]
        AuthCtx[Auth Context & State]
        AxiosLayer[Axios Interceptors & Services]
        UIComponents <--> AuthCtx
        AuthCtx <--> AxiosLayer
    end

    subgraph Gateway ["API Gateway & Security"]
        HTTPReq[HTTP Requests]
        JWTVerrify[JWT Verification Middleware]
        RoleDecorators["RBAC Guards (@student_required, @company_required, @admin_required)"]
        AxiosLayer --> HTTPReq
        HTTPReq --> JWTVerrify
        JWTVerrify --> RoleDecorators
    end

    subgraph Controllers ["Flask Controller & Validation"]
        Routers[Blueprint Routers]
        MarshmallowSchemas[Marshmallow Input Schemas]
        RoleDecorators --> Routers
        Routers --> MarshmallowSchemas
    end

    subgraph Logic ["Business Service Layer"]
        Services[Domain Services - auth, student, company, job, application, interview]
        PDFGenerator[ReportLab Offer Letter Engine]
        SocketNotifier[Socket.IO Real-Time Push Engine]
        MarshmallowSchemas --> Services
        Services --> PDFGenerator
        Services --> SocketNotifier
    end

    subgraph Storage ["Persistence & Database"]
        ORM[SQLAlchemy ORM Models]
        DB[(Database - MySQL / SQLite)]
        Disk[Local Disk File Storage]
        Services --> ORM
        Services --> Disk
        ORM --> DB
    end

    SocketNotifier -.->|WebSocket 'new_notification'| UIComponents
```

---

## 25. How to Run the Project

### Prerequisites
* Python 3.10+
* Node.js 18+ & npm
* Git

### Step-by-Step Setup

1. **Clone Repository & Environment Configuration**:
   ```bash
   cd campus-placement-portal/backend
   cp .env.example .env
   ```

2. **Backend Installation & Startup**:
   ```bash
   cd backend
   python -m venv .venv
   # Windows:
   .\.venv\Scripts\activate
   # Linux/macOS:
   # source .venv/bin/activate

   pip install -r requirements.txt
   flask db upgrade
   python run.py
   ```
   *Backend REST API runs at: `http://localhost:5000`*

3. **Frontend Installation & Startup**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   *Frontend application runs at: `http://localhost:5173`*

4. **Running Verification Commands**:
   * **Run Backend Unit/Integration Tests**:
     ```bash
     cd backend
     .\.venv\Scripts\python.exe -m pytest
     ```
   * **Run Frontend Production Build**:
     ```bash
     cd frontend
     npm run build
     ```

---

## 26. Common Problems and Solutions

| Encountered Problem | Root Cause | Implemented Resolution |
| :--- | :--- | :--- |
| **`422 Validation failed.` on empty string inputs** | Marshmallow strict validation rejecting optional empty strings or unexpected query fields | Added `class Meta: unknown = EXCLUDE` across schemas and added pre-load field mapping hooks. |
| **SQLite Session Lock in Pytest** | Database connections retaining open locks across test module teardowns | Added explicit `db.session.rollback()` and `PRAGMA foreign_keys = OFF` table cleanup in test fixtures. |
| **Salary Field Name Mismatch** | Frontend submitting `salary_min`/`salary_max` while backend model uses `ctc_min`/`ctc_max` | Implemented `@pre_load` field alias mapper in `CreateJobSchema` and `UpdateJobSchema`. |
| **Application List Role Conflict** | Student application list route throwing 403 when called by generic listing endpoints | Refactored `GET /api/applications/` to dynamically dispatch results based on caller's authenticated role. |

---

## 27. Viva Questions and Answers

#### Q1: Why did you choose React for the frontend?
**Answer**: React provides a component-based declarative architecture and virtual DOM rendering, enabling high reusability, modular state management, and seamless single-page application (SPA) user experiences without page reloads.

#### Q2: Why did you select Flask for the backend API?
**Answer**: Flask is a lightweight Python web framework that offers complete architectural freedom. It allows us to implement a clean Application Factory pattern, modular Blueprint routing, and precise integration with SQLAlchemy ORM and Marshmallow schemas.

#### Q3: What is the difference between REST and traditional web application architectures?
**Answer**: Traditional web apps return HTML pages rendered by the server. A REST API returns raw, structured data (JSON) over HTTP stateless endpoints, completely decoupling backend business logic from presentation clients like React.

#### Q4: How does JWT authentication work in your portal?
**Answer**: Upon successful credential verification, the backend signs and issues a JSON Web Token containing the user ID and role payload. The client stores this token and attaches it to every subsequent request header as `Authorization: Bearer <token>`.

#### Q5: What is the difference between Authentication and Authorization?
**Answer**: Authentication verifies identity (*who you are* via login credentials). Authorization verifies permission (*what you are allowed to do* via role-based access controls like `@student_required`).

#### Q6: What is RBAC and how is it implemented in your code?
**Answer**: Role-Based Access Control restricts resource access according to user roles (`STUDENT`, `COMPANY`, `ADMIN`). It is enforced on the backend via custom Python decorators (`@admin_required`, etc.) and on the frontend via `RoleRoute` components.

#### Q7: Why do you use both access tokens and refresh tokens?
**Answer**: Short-lived access tokens (60 mins) minimize security risk if intercepted. Long-lived refresh tokens (30 days) allow users to obtain new access tokens without requiring frequent manual re-logins.

#### Q8: What is SQLAlchemy and why use an ORM instead of raw SQL queries?
**Answer**: SQLAlchemy is an Object-Relational Mapper that abstracts database interaction into Python classes. It prevents SQL injection attacks, manages database migrations, provides object caching, and allows database engine portability between SQLite and MySQL.

#### Q9: What is Marshmallow and what role does it play?
**Answer**: Marshmallow handles serialization (converting DB models to JSON) and deserialization (validating incoming HTTP JSON payloads into clean Python dictionaries before database processing).

#### Q10: How do you handle file uploads securely?
**Answer**: Files are validated using `file_handler.py`, which sanitizes filenames via `secure_filename`, enforces file size limits, verifies MIME types (`.pdf`, `.docx`, `.png`), and saves files outside public web roots with randomized identifiers.

#### Q11: How does a student apply for a job internally?
**Answer**: The student sends `POST /api/applications/`. The backend verifies JWT claims, checks role == STUDENT, validates job status == OPEN, evaluates student eligibility (`Job.is_student_eligible`), checks for duplicate submissions, and creates an `Application` record with status `APPLIED`.

#### Q12: How does the company review job applicants?
**Answer**: The recruiter calls `GET /api/applications/company/applications`, which queries all `Application` records linked to jobs posted by that company, including student profiles and resume download links.

#### Q13: How does admin verification of companies work?
**Answer**: New companies register with `is_verified = False`. Admins view pending companies via `/api/admin/companies` and send `PATCH /api/companies/<id>/verify` to approve them. Only verified companies can activate job postings.

#### Q14: How are user passwords secured in the database?
**Answer**: Passwords are hashed using PBKDF2-SHA256 with random salts via `werkzeug.security.generate_password_hash`. Raw passwords are never logged or stored.

#### Q15: How does the application state machine work?
**Answer**: Application status follows valid state transitions (`APPLIED` → `UNDER_REVIEW` → `SHORTLISTED` → `INTERVIEW_SCHEDULED` → `SELECTED`/`REJECTED`). Invalid transitions raise `InvalidStatusTransitionError` (HTTP 409).

#### Q16: How do WebSockets work in this project?
**Answer**: Flask-SocketIO manages WebSocket connections. When an application status changes or an interview is scheduled, `notification_service` emits a `new_notification` event to the user's Socket.IO room (`user_<id>`), instantly updating the frontend UI.

#### Q17: How did you fix the `Validation failed.` bug during development?
**Answer**: We added `class Meta: unknown = EXCLUDE` to Marshmallow schemas to strip unexpected parameters, added `@pre_load` hooks to map frontend field aliases, and updated route handlers to dynamically return role-scoped responses.

#### Q18: What HTTP status codes does your API return?
**Answer**: 200 OK (success), 201 Created (resource created), 400 Bad Request (malformed input), 401 Unauthorized (invalid/missing token), 403 Forbidden (role permission denied), 404 Not Found (missing resource), 422 Unprocessable Entity (validation error), and 500 Internal Error.

#### Q19: What is the purpose of `.env` and `.env.example` files?
**Answer**: `.env` holds secret environment variables (`SECRET_KEY`, `JWT_SECRET_KEY`) for local runtime and is excluded from git for security. `.env.example` provides a safe template with placeholder values for team developers.

#### Q20: How are PDF offer letters generated?
**Answer**: When an application reaches `SELECTED` status, `pdf_service.py` uses ReportLab to dynamically construct a PDF document containing candidate details, designation, CTC, company info, and institutional verification signatures.

#### Q21: How do administrative CSV exports work?
**Answer**: `admin_routes.py` queries placement records, application logs, or company directories, formats data into CSV strings with UTF-8 BOM encoding, and streams them as downloadable HTTP file attachments using Flask's `Response`.

#### Q22: What testing strategies were implemented?
**Answer**: We implemented 399 automated Pytest unit and integration tests covering all services, schemas, models, and API endpoints, alongside automated Playwright browser E2E tests validating end-to-end user workflows.

#### Q23: How do you prevent duplicate job applications?
**Answer**: The database model includes a unique constraint on `(student_id, job_id)`, and `application_service.py` explicitly queries for existing application records before allowing an insert.

#### Q24: How does eligibility checking work for jobs?
**Answer**: `Job.is_student_eligible(student)` evaluates if `student.cgpa >= job.min_cgpa`, `student.backlogs <= job.max_backlogs`, and `student.department` matches `job.eligible_departments_list`.

#### Q25: What is CORS and why is Flask-CORS required?
**Answer**: Cross-Origin Resource Sharing (CORS) is a browser security mechanism that blocks web pages from making API calls to a different domain/port. Flask-CORS configures headers to allow our React frontend (`localhost:5173`) to communicate with our Flask backend (`localhost:5000`).

#### Q26: How does Axios handle expired tokens automatically?
**Answer**: An Axios response interceptor detects HTTP 401 responses, dispatches a token refresh call using the refresh token, updates `localStorage` with the new access token, and retries the original request seamlessly.

#### Q27: What database indexes were added for optimization?
**Answer**: Foreign key columns (`user_id`, `student_id`, `company_id`, `job_id`, `application_id`) and high-frequency search fields (`roll_number`, `email`, `status`) are indexed for fast lookup queries.

#### Q28: How does soft deletion work in your models?
**Answer**: Models inheriting `SoftDeleteMixin` contain a `deleted_at` timestamp column. Calling `soft_delete()` sets `deleted_at = utcnow()`, marking the record logically deleted while preserving historical data.

#### Q29: What are the current limitations of the system?
**Answer**: Email sending currently relies on internal/console notifications (SMTP integration can be enabled), and multi-file resume uploads per candidate are currently constrained to single active resume documents.

#### Q30: What future enhancements could be added?
**Answer**: Integrating video interview platforms (Zoom/WebRTC), AI resume keyword parsing, automated email notifications via SendGrid/AWS SES, and mobile application wrappers using React Native.

---

## 28. One-Minute Project Explanation

> "The Campus Placement Portal is a full-stack web application built using React, Vite, and Tailwind CSS on the frontend, and Flask, SQLAlchemy, and MySQL/SQLite on the backend. It automates campus recruitment by connecting Students, Company Recruiters, and Placement Cell Administrators into a single synchronized workflow. 
> 
> Students can upload resumes, browse eligible job postings verified against their CGPA and department, submit applications, and track multi-round interview schedules. Recruiters post jobs, review candidate applications, manage application status transitions through a strict state machine, and schedule interviews. Placement Administrators verify corporate registrations, oversee global placement statistics, audit candidate pipelines, and export CSV reports. 
> 
> The system enforces strict security using JSON Web Tokens (JWT) and Role-Based Access Control decorators. It features a 100% passing Pytest suite of 399 tests, clean production build compilation, real-time Socket.IO notifications, dynamic ReportLab PDF offer letter generation, and verified Playwright browser end-to-end testing with zero console or network errors."

---

## 29. Five-Minute Project Explanation

> **1. Problem Statement & Motivation**:
> "In traditional campus placement drives, recruitment operations are fragmented across spreadsheets, email threads, and paper resumes. This causes significant administrative overhead, manual verification errors regarding student eligibility, opaque application tracking for candidates, and lack of real-time placement statistics for institutional coordinators."
> 
> **2. Solution Overview**:
> "To solve these challenges, we developed the Campus Placement Portal — a role-segregated, single-page web application that unifies students, corporate recruiters, and institutional placement administrators into a secure, automated workflow."
> 
> **3. System Architecture & Tech Stack**:
> "Our architecture is fully decoupled:
> * **Frontend**: Built with React 18, Vite, React Router, Tailwind CSS, and Axios. Form management is handled using React Hook Form and Zod schema validation.
> * **Backend**: Built with Python Flask using the Application Factory pattern and Blueprint REST routers. Request payload validation is enforced via Marshmallow schemas, business logic is isolated in a dedicated service layer, and database interactions are managed using SQLAlchemy ORM.
> * **Database**: Supports SQLite for local execution and MySQL 8.x for production, using relational models with explicit foreign keys, indexes, and soft deletion mixins.
> * **Real-time & Document Processing**: Uses Flask-SocketIO for instant WebSocket notifications and ReportLab for dynamic PDF offer letter generation."
> 
> **4. Core Workflows & Role Capabilities**:
> "* **Student Role**: Students complete academic profiles, upload PDF resumes, browse active jobs, and apply. The system automatically enforces eligibility rules checking CGPA, allowed backlogs, and academic department before allowing submission. Students track their application status through every round and download PDF offer letters when selected.
> * **Company Role**: Recruiters register corporate profiles, await admin verification, post job vacancies, evaluate applicants, update application statuses across an enforced state machine (`APPLIED` → `UNDER_REVIEW` → `SHORTLISTED` → `INTERVIEW_SCHEDULED` → `SELECTED`/`REJECTED`), schedule interview rounds, and record candidate scores.
> * **Admin Role**: Placement Cell Officers verify company credentials, manage user activations, audit global job/application/interview data, monitor placement metrics, and stream UTF-8 CSV data exports."
> 
> **5. Security & Quality Assurance**:
> "Security is implemented at every layer: dual-token JWT authentication (access and refresh tokens), PBKDF2-SHA256 password hashing, backend role-guard decorators (`@admin_required`, `@company_required`, `@student_required`), input sanitization, and strict environment variable secret isolation via `.env`.
> 
> The project has been rigorously tested:
> * **Backend Tests**: 399 out of 399 unit and integration Pytest cases passed (100% pass rate).
> * **Frontend Build**: Production build via Vite (`npm run build`) compiles cleanly in 29.55 seconds.
> * **E2E Browser Verification**: Complete Playwright automated browser testing verified all Student, Company, and Admin user flows with 0 browser console errors and 0 failed network requests."

---

## 30. Final Project Status

| Project Area | Status | Verification Details |
| :--- | :--- | :--- |
| **Frontend Production Build** | **PASS** | Clean compilation via Vite (`npm run build`) with zero warnings or errors. |
| **Backend REST API** | **PASS** | Modular Flask Blueprint architecture with complete service isolation. |
| **Database Architecture** | **PASS** | SQLAlchemy ORM models with SQLite/MySQL dual database support. |
| **Authentication System** | **PASS** | Dual JWT (Access & Refresh tokens) with PBKDF2-SHA256 password hashing. |
| **Authorization (RBAC)** | **PASS** | Strict backend decorators (`@student_required`, `@company_required`, `@admin_required`) & `RoleRoute` frontend guards. |
| **Student Workflow** | **PASS** | Verified registration, login, profile edit, resume upload, job search, application, and tracking. |
| **Company Workflow** | **PASS** | Verified registration, verification workflow, profile edit, job creation, applicant review, status management, and interview scheduling. |
| **Admin Workflow** | **PASS** | Verified admin login, company verification, student/company audit, placement stats, and CSV exports. |
| **Job Management** | **PASS** | Verified job posting, eligibility engine (`Job.is_student_eligible`), search filtering, and status updates. |
| **Application Lifecycle** | **PASS** | State machine enforced (`APPLIED` → `UNDER_REVIEW` → `SHORTLISTED` → `INTERVIEW_SCHEDULED` → `SELECTED`/`REJECTED`/`WITHDRAWN`). |
| **Interview Management** | **PASS** | Multi-round scheduling, mode validation (`ONLINE`/`IN_PERSON`/`HYBRID`), and score/feedback tracking. |
| **Notification System** | **PASS** | Database notifications supplemented by real-time Socket.IO WebSocket push events (`new_notification`). |
| **Backend Pytest Suite** | **399 / 399 PASS** | 100% test pass rate across all 399 unit and integration test cases. |
| **Playwright E2E Tests** | **PASS** | 100% automated browser workflow verification with 0 console errors and 0 failed network requests. |

### System Limitations & Technical Considerations
1. **Email Delivery**: Notifications are stored in the database and delivered via real-time WebSockets. SMTP email sending can be integrated by attaching an email dispatch hook in `notification_service.py`.
2. **Single Resume Active Profile**: Students maintain one active primary resume document at a time for job applications.
