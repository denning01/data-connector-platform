# Data Connector Platform

A production-grade full-stack application for connecting to multiple databases, batch-extracting data, editing it inline, and persisting it with dual storage (PostgreSQL + file system).

---

## Quick Start

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env – set DJANGO_SECRET_KEY, POSTGRES_PASSWORD, ENCRYPTION_KEY
# Generate an encryption key:
#   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# 2. Start everything
docker-compose up --build 

#or docker compose up --build



# Frontend → http://localhost:3000
# Backend  → http://localhost:8000
# Admin    → http://localhost:8000/admin/
```

---

## Architecture

```
data-connector-platform/
├── backend/
│   ├── core/               Django project (settings, urls, wsgi)
│   ├── api/
│   │   ├── models/         Data models (DatabaseConnection, ExtractionJob, SubmittedRecord, ExportFile)
│   │   ├── serializers.py  DRF serializers with validation
│   │   ├── views/          Thin view layer – delegates to services
│   │   ├── services/       Business logic layer
│   │   │   ├── connection_service.py
│   │   │   ├── extraction_service.py
│   │   │   └── submission_service.py
│   │   ├── permissions.py  Custom RBAC permission classes
│   │   ├── utils/          Encryption, exception handler
│   │   └── migrations/
│   ├── connectors/         Connector abstraction layer
│   │   ├── base_connector.py      Abstract base class
│   │   ├── postgres_connector.py
│   │   ├── mysql_connector.py
│   │   ├── mongo_connector.py
│   │   ├── clickhouse_connector.py
│   │   └── factory.py             Factory pattern
│   └── tests/
│       ├── test_connectors.py
│       └── test_api.py
├── frontend/
│   ├── pages/              Next.js pages (login, register, dashboard, connections, extract, data, files)
│   ├── components/         Layout, DataGrid, ConnectionCard, ConnectionForm, withAuth
│   ├── services/           API client + service modules
│   ├── hooks/              useAuthStore (Zustand), useConnections, useDataGrid
│   ├── types/              TypeScript interfaces
│   └── styles/             Global CSS with design tokens
└── docker-compose.yml
```

---

## Key Design Decisions

### 1. Connector Abstraction Layer
Every database connector implements `BaseConnector` (abstract class) via:
- `connect()` – establish connection
- `fetch_batch(batch_size)` – retrieve rows as `list[dict]`
- `close()` – release resources

`ConnectorFactory.create(db_type, config)` maps type strings to concrete classes via a registry dict. Adding a new database requires only one new file + one registry entry.

### 2. Layered Backend Architecture
Views are intentionally thin and contain no business logic:
- **Views** → receive/validate HTTP requests, call service layer, return responses
- **Services** → all business logic, DB queries, orchestration
- **Connectors** → all external DB communication

### 3. Credential Encryption
Passwords are stored encrypted using Fernet (AES-128-CBC + HMAC-SHA256) from the `cryptography` library. The key is stored in the environment variable `ENCRYPTION_KEY`. Decryption happens only in the service layer, never in views or serializers.

### 4. Dual Storage on Submission
When users submit edited data, two writes happen atomically:
- **PostgreSQL** – `SubmittedRecord` rows (one per data row) via `bulk_create`
- **File system** – JSON or CSV file saved to `/media/exports/<db_type>/<conn_name>/<timestamp>.<ext>`

The file includes metadata (timestamp, source DB type, connection name) alongside the data.

### 5. Role-Based Access Control
- `IsAdmin` – grants access only to users with `profile.role == "admin"`
- `IsOwnerOrAdmin` – object-level; owner or admin can access
- `CanAccessFile` – owner, anyone in `shared_with`, or admin can access export files

### 6. JWT Authentication
Access tokens (1h lifetime) and refresh tokens (7d) via `djangorestframework-simplejwt`. The frontend Axios interceptor automatically refreshes expired access tokens; on refresh failure it clears cookies and redirects to login.

### 7. Frontend Change Tracking
The `useDataGrid` hook maintains a `Map<rowIndex, EditedRow>` tracking original vs. edited state per row. Users can submit only edited rows or all rows. Individual rows can be reverted. The TanStack Table instance is computed from the live `rows` state so edits are reflected immediately.

---

## API Reference

All endpoints require `Authorization: Bearer <token>` except auth endpoints.

### Authentication

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register/` | Create account → returns tokens |
| POST | `/api/auth/login/` | Login → returns tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET | `/api/auth/me/` | Current user info |

### Connections

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/connections/` | List user's connections |
| POST | `/api/connections/` | Create connection |
| GET | `/api/connections/<id>/` | Get connection |
| PUT | `/api/connections/<id>/` | Update connection |
| DELETE | `/api/connections/<id>/` | Delete connection |
| POST | `/api/connections/<id>/test/` | Test connectivity |

**Create connection payload:**
```json
{
  "name": "my-postgres",
  "db_type": "postgresql",
  "host": "db.example.com",
  "port": 5432,
  "database": "mydb",
  "username": "admin",
  "password": "secret",
  "extra_config": {}
}
```

### Data Pipeline

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/extract/` | Run batch extraction |
| POST | `/api/submit-data/` | Submit edited rows |
| GET | `/api/jobs/` | List extraction jobs |

**Extract payload:**
```json
{ "connection_id": 1, "batch_size": 500 }
```

**Submit payload:**
```json
{
  "connection_id": 1,
  "rows": [{ "col": "value" }],
  "format": "json"
}
```

### Files

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/files/` | List accessible files |
| GET | `/api/files/<id>/` | Get file metadata |
| DELETE | `/api/files/<id>/` | Delete file |
| POST | `/api/files/<id>/share/` | Share with users |

**Share payload:**
```json
{ "usernames": ["alice", "bob"] }
```

### Response envelope

All responses follow:
```json
{
  "success": true,
  "data": { ... }
}
```
Errors:
```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Human-readable message",
    "details": { ... }
  }
}
```

---

## Running Tests

```bash
# Inside the backend container
docker-compose exec backend python manage.py test tests

# Or locally
cd backend
pip install -r requirements.txt
python manage.py test tests --settings=core.settings
```

---

## Extending with a New Connector

1. Create `backend/connectors/redis_connector.py` implementing `BaseConnector`
2. Add to registry in `factory.py`:
   ```python
   "redis": RedisConnector,
   ```
3. Add `("redis", "Redis")` to `DatabaseConnection.DB_TYPES` in models
4. Add a migration
5. Install the driver in `requirements.txt`

That's it. No other files need to change.

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DJANGO_SECRET_KEY` | Django secret key | Yes |
| `DJANGO_DEBUG` | Debug mode (False in prod) | No |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts | Yes |
| `DATABASE_URL` | PostgreSQL DSN | Yes |
| `ENCRYPTION_KEY` | Fernet key for credential encryption | Yes |
| `CORS_ALLOWED_ORIGINS` | Comma-separated origins | Yes |
| `NEXT_PUBLIC_API_URL` | Backend base URL (frontend) | Yes |
