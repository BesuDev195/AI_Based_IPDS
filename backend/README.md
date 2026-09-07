# AI-Based Network Intrusion Detection & Prevention System (AI-NIDPS) — Backend

A modular, production-ready FastAPI backend designed to detect and mitigate malicious network activities using Machine Learning and automated firewall actions.

---

## 1. Project Overview & Architecture

The **AI-NIDPS** backend acts as the central security intelligence layer. It ingests network traffic and flow telemetry, extracts normalized feature vectors, executes machine learning inference to identify malicious patterns, stores structured audit logs in PostgreSQL (via Supabase), and triggers automated IP mitigation rules when high-confidence intrusions are detected.

### Version 1 Target Attack Classes
To maintain a clean and manageable scope for this academic milestone, the ML engine classifies network traffic into three categories:
* **`BENIGN`**: Normal, authorized network operations.
* **`DoS`**: Volumetric Denial-of-Service and SYN-flood attempts.
* **`PortScan`**: Reconnaissance and systematic port sweeps.

### Data Flow & Prevention Pipeline
```text
Network Logs / Packet Flow Data
               │
               ▼
   FastAPI REST Ingestion Layer
  (/api/v1/detection/analyze, /batch)
               │
               ▼
   Feature Extraction & Scaling
       (TrafficPreprocessor)
               │
               ▼
       ML Inference Engine
 (ModelLoader: Trained scikit-learn model
     or Heuristic Fallback Engine)
               │
       ┌───────┴───────┐
       │               │
  [ BENIGN ]       [ ATTACK: DoS / PortScan ]
       │               │
       ▼               ▼
  Log Event       1. Create Security Alert in DB
  to Database     2. Check Auto-Prevention Policy
                       │
                       ▼
               Prevention Engine
           (Firewall Adapter Pattern)
                       │
                       ▼
          Generate Firewall Rule (DROP)
          & Record Blocked IP with Expiry
```

---

## 2. Directory Structure

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI application factory, CORS, lifespan, exception handlers
│   ├── config.py                # Pydantic BaseSettings (.env configuration)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py              # DB sessions, auth dependencies, service singletons
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py        # Central API V1 router
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           ├── health.py    # System health, DB connectivity, ML model status
│   │           ├── detection.py # Network traffic ingestion (/analyze, /batch, /logs)
│   │           ├── alerts.py    # Security incident alerts & resolution
│   │           ├── prevention.py# IP blocking, firewall rule inspection, unblocking
│   │           └── stats.py     # High-level metrics for dashboard
│   ├── core/
│   │   ├── __init__.py
│   │   ├── exceptions.py        # Custom domain exceptions & HTTP error handlers
│   │   ├── logging.py           # Structured logging configuration
│   │   └── security.py          # API key validation, IP validation utilities
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py              # SQLAlchemy DeclarativeBase & timestamp mixins
│   │   ├── session.py           # Async SQLAlchemy engine & session factory
│   │   └── supabase.py          # Supabase client wrapper
│   ├── models/
│   │   ├── __init__.py
│   │   ├── network_log.py       # Stored network flow events
│   │   ├── alert.py             # Security incident alerts
│   │   └── blocked_ip.py        # Firewall rules & blocked IP records
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py            # Enums (AttackType, ActionTaken, SeverityLevel)
│   │   ├── network_log.py       # Inbound traffic flow validation
│   │   ├── detection.py         # Prediction request & response schemas
│   │   ├── alert.py             # Alert query & response schemas
│   │   └── prevention.py        # Block/unblock request & rule schemas
│   ├── services/
│   │   ├── __init__.py
│   │   ├── detection_service.py # Orchestrates preprocessing -> ML -> alerts -> blocking
│   │   └── prevention_service.py# Adapter-based IP blocking (Simulation & OS firewall)
│   └── ml/
│       ├── __init__.py
│       ├── model_loader.py      # Artifact loader with fallback heuristic mode
│       ├── preprocessor.py      # Feature engineering & scaling pipeline
│       ├── predictor.py         # Inference executor returning typed results
│       └── saved_models/
│           ├── .gitkeep
│           └── README.md        # Guide on how to export and drop trained models
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Test fixtures, in-memory DB, async test client
│   ├── test_health.py           # Health endpoint tests
│   ├── test_detection.py        # Ingestion, DoS, and PortScan detection tests
│   ├── test_prevention.py       # IP blocking and rule generation tests
│   └── test_schemas.py          # Pydantic input validation tests
├── .env.example                 # Environment configuration template
├── .gitignore                   # Ignores venv, caches, logs, model weights
├── requirements.txt             # Python dependencies
└── README.md                    # This documentation file
```

---

## 3. Database: PostgreSQL via Supabase

The backend uses **SQLAlchemy 2.0 async engine** (`asyncpg` driver) for direct compatibility with Supabase PostgreSQL.

### Connecting to Supabase
1. In your Supabase Dashboard, navigate to **Project Settings -> Database**.
2. Copy your Connection String (URI).
3. In your `.env` file, configure `DATABASE_URL`:

```bash
# Direct Connection (Port 5432):
DATABASE_URL="postgresql+asyncpg://postgres:YOUR_PASSWORD@db.YOUR_PROJECT_REF.supabase.co:5432/postgres"

# OR Transaction Pooler (Port 6543, recommended for cloud deployments):
DATABASE_URL="postgresql+asyncpg://postgres.YOUR_PROJECT_REF:YOUR_PASSWORD@aws-0-region.pooler.supabase.com:6543/postgres"
```

> **Zero-Config Local Fallback:**
> If `DATABASE_URL` is omitted or left as `sqlite+aiosqlite:///./ai_nidps.db`, the application automatically uses an asynchronous SQLite database. This allows developers to test without creating an external Supabase account.

---

## 4. Machine Learning Integration

The ML component is completely decoupled from the API logic:

1. **Artifact Location:** Place your trained model file inside `app/ml/saved_models/model.joblib`.
2. **Preprocessing Scaler:** If your pipeline uses a `StandardScaler` or `MinMaxScaler`, save it as `app/ml/saved_models/scaler.joblib`.
3. **Resilient Fallback:** If no trained model is present, `ModelLoader` automatically activates a **Heuristic Fallback Engine**. This engine evaluates flow attributes (e.g. packet rates, byte transfers, SYN/ACK flag patterns) to simulate realistic classifications and confidence scores. This ensures the application and all test suites can run immediately before model training is complete.

---

## 5. Intrusion Prevention & Firewall Architecture

The prevention engine utilizes the **Adapter Design Pattern**:
* **`simulation` (Default):** Generates valid `iptables` / `nftables` rules, saves the blocked IP and expiry to the database, and logs the action without modifying your local host's firewall tables. This is safe for development and academic presentations.
* **`iptables`:** Generates production Linux `iptables -I INPUT -s <IP> -j DROP` commands.

### Auto-Prevention Toggle
In `.env`:
```bash
AUTO_PREVENTION_ENABLED=true
DETECTION_CONFIDENCE_THRESHOLD=0.75
DEFAULT_BLOCK_DURATION_MINUTES=60
```
When an attack is detected with confidence exceeding `DETECTION_CONFIDENCE_THRESHOLD`, the source IP is automatically added to the active blocklist and assigned an expiration timestamp.

---

## 6. Sysadmin Authentication & Authorization

The system enforces role-based access control using **JWT tokens** and **bcrypt** password hashing:

```text
Sysadmin -> POST /api/v1/auth/login -> JWT Access Token -> Protected Endpoints (Alerts, Logs, Rules, Stats)
```

### Initial Sysadmin Account Provisioning
When the application starts for the first time, if no Sysadmin account exists in the database, `AuthService.initialize_first_sysadmin()` automatically creates the default administrator using credentials defined in `.env`:
* **Default Username:** `sysadmin`
* **Default Email:** `admin@ai-nidps.local`
* **Default Password:** `Admin@NIDPS2026!` (Configurable via `FIRST_SYSADMIN_PASSWORD`)

> Passwords are never stored in plaintext. They are automatically hashed using **bcrypt** with a unique salt before insertion.

---

## 7. Installation & Quick Start

### Prerequisites
* Python 3.10+
* Virtual environment tool (`venv`)

### 1. Setup Virtual Environment
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
cp .env.example .env
# Edit .env to set your SUPABASE credentials and custom admin password
```

### 4. Run Development Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

* **Interactive OpenAPI Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
* **ReDoc Documentation:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
* **Health Endpoint:** [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

---

## 8. Running the Test Suite

The test suite uses `pytest` and `pytest-asyncio` with an isolated in-memory SQLite database:

```bash
cd backend
pytest tests/ -v
```

---

## 9. API Reference Summary

### Authentication Endpoints (Public & Self)
| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/login` | None (Public) | Log in with username/email + password, returns JWT |
| `POST` | `/api/v1/auth/login/oauth2`| None (Public) | Form-based login for Swagger UI Authorization |
| `GET` | `/api/v1/auth/me` | **Bearer Token** | Get currently authenticated Sysadmin profile |
| `POST` | `/api/v1/auth/logout` | **Bearer Token** | Acknowledge logout session |

### Detection & Traffic Endpoints
| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/detection/analyze` | API Key (Optional) | Real-time flow analysis & automated prevention |
| `POST` | `/api/v1/detection/batch` | API Key (Optional) | Batch network flow analysis |
| `GET` | `/api/v1/detection/logs` | **Bearer Token** | Query stored network flow logs (paginated) |

### Security Incident & Prevention Endpoints (Protected)
| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/alerts` | **Bearer Token** | List intrusion alerts (filter by severity/type) |
| `GET` | `/api/v1/alerts/{alert_id}`| **Bearer Token** | View specific alert details |
| `PATCH`| `/api/v1/alerts/{alert_id}`| **Bearer Token** | Resolve or add notes to an alert |
| `GET` | `/api/v1/prevention/blocked-ips`| **Bearer Token** | List currently blocked IP addresses and history |
| `POST` | `/api/v1/prevention/block` | **Bearer Token** | Manually block an IP address |
| `POST` | `/api/v1/prevention/unblock` | **Bearer Token** | Unblock a blocked IP address |
| `GET` | `/api/v1/prevention/rules/{ip}` | **Bearer Token** | View generated firewall rule command for an IP |
| `GET` | `/api/v1/stats/summary` | **Bearer Token** | Dashboard summary metrics (events, attacks, blocks) |

---

## 10. Example API Usage with cURL

### 1. Sysadmin Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/json" \
     -d '{
       "username_or_email": "sysadmin",
       "password": "Admin@NIDPS2026!"
     }'
```
**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsIn...",
  "token_type": "bearer",
  "role": "SYSADMIN",
  "expires_in_minutes": 60
}
```

### 2. Accessing Protected Profile (`/auth/me`)
```bash
curl -X GET "http://localhost:8000/api/v1/auth/me" \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 3. Viewing Security Alerts
```bash
curl -X GET "http://localhost:8000/api/v1/alerts?is_resolved=false" \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 4. Manually Blocking an IP
```bash
curl -X POST "http://localhost:8000/api/v1/prevention/block" \
     -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "ip_address": "198.51.100.42",
       "reason": "Hostile port scan detected manually",
       "duration_minutes": 120
     }'
```

