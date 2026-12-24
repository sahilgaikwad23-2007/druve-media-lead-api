# Druve Media – Mini Lead Management API

A clean, production-structured REST API built with **FastAPI**, **SQLAlchemy 2.x**, **Pydantic v2**, and **PostgreSQL** to capture, search, filter, update, and manage prospective client leads for Druve Media.

## Tech Stack

- **Language:** Python 3.11+ (verified on Python 3.14.6)
- **Web Framework:** FastAPI + Uvicorn
- **ORM & Database:** SQLAlchemy 2.x + PostgreSQL (`psycopg2-binary`)
- **Validation & Settings:** Pydantic v2 (`pydantic[email]`) + `pydantic-settings`
- **Testing:** `pytest` + `httpx` (`FastAPI TestClient`)
- **API Client Collection:** Postman Collection v2.1

## Project Structure

```text
druve-media-lead-api/
├── config.py                                        # Environment settings via pydantic-settings
├── database.py                                      # SQLAlchemy engine, SessionLocal, Base, get_db()
├── models.py                                        # Lead ORM model, LeadSource & LeadStatus enums
├── schemas.py                                       # Pydantic v2 request/response schemas
├── crud_leads.py                                    # Create, read, partial update, delete DB operations
├── crud_query.py                                    # Case-insensitive search, status filtering, pagination
├── main.py                                          # FastAPI app, lifespan table init, /health, error handler
├── routes/
│   ├── __init__.py
│   └── leads.py                                     # /leads endpoints and query/path parameter validation
├── tests/
│   └── test_leads.py                                # Automated pytest suite (isolated DB override)
├── postman/
│   └── lead_management_api.postman_collection.json  # Postman v2.1 collection with test script
├── requirements.txt
├── .env.example
└── .gitignore
```

## Prerequisites

- Python 3.10+ installed
- PostgreSQL 15+ (verified on PostgreSQL 17.12) running locally on port `5432`
- Git

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/sahilgaikwad23-2007/druve-media-lead-api.git
cd druve-media-lead-api
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Create the PostgreSQL database

Connect to PostgreSQL (`psql -U postgres`) and create the database if it does not already exist:

```sql
CREATE DATABASE lead_management;
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and replace `YOUR_PASSWORD` with your local PostgreSQL password:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

Example `.env`:
```dotenv
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/lead_management
```

## Running the Server

Start the development server with auto-reload:

```bash
uvicorn main:app --reload
```

On startup, the FastAPI `lifespan` hook runs `Base.metadata.create_all(bind=engine)` to ensure the `leads` table and PostgreSQL enum types (`lead_source`, `lead_status`) exist.

- **API Base URL:** `http://127.0.0.1:8000`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

## API Endpoints

| Method | Path | Query / Body Parameters | Success Code | Error Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | None | `200 OK` | — |
| `POST` | `/leads` | JSON body (`LeadCreate`: `name`, `phone`, `source`, optional `email`, `status`) | `201 Created` | `422`, `500` |
| `GET` | `/leads` | Query: `search` (`str`), `status` (`LeadStatus`), `page` (`>=1`), `limit` (`1..100`) | `200 OK` | `422`, `500` |
| `GET` | `/leads/{lead_id}` | Path: `lead_id` (`UUID`) | `200 OK` | `404`, `422`, `500` |
| `PATCH` | `/leads/{lead_id}` | Path: `lead_id` (`UUID`), JSON body (`LeadUpdate`, partial fields) | `200 OK` | `404`, `422`, `500` |
| `DELETE` | `/leads/{lead_id}` | Path: `lead_id` (`UUID`) | `204 No Content` | `404`, `422`, `500` |

### Allowed Enum Values

- **`source` (`LeadSource`):** `WhatsApp`, `Instagram`, `Website`, `Manual`
- **`status` (`LeadStatus`):** `New` (default), `Contacted`, `Converted`, `Lost`

## Sample `curl` Commands

```bash
# Health check
curl http://127.0.0.1:8000/health

# Create a lead
curl -X POST http://127.0.0.1:8000/leads \
  -H "Content-Type: application/json" \
  -d '{"name":"Aarav Sharma","phone":"+919876543210","email":"aarav@example.com","source":"WhatsApp"}'

# Search, filter by status, and paginate
curl "http://127.0.0.1:8000/leads?search=Aarav&status=New&page=1&limit=10"

# Get a lead by ID
curl http://127.0.0.1:8000/leads/<LEAD_UUID>

# Partially update a lead
curl -X PATCH http://127.0.0.1:8000/leads/<LEAD_UUID> \
  -H "Content-Type: application/json" \
  -d '{"status":"Contacted"}'

# Delete a lead
curl -X DELETE http://127.0.0.1:8000/leads/<LEAD_UUID>
```

## Running Automated Tests

The test suite overrides `get_db` with an isolated database so running `pytest` never alters data in your `lead_management` database.

**Default run (isolated in-memory SQLite):**
```bash
pytest -v
```

**Run against a dedicated PostgreSQL test database:**
1. Create a separate database (e.g. `CREATE DATABASE lead_management_test;`).
2. Set `TEST_DATABASE_URL` and run `pytest`:

```powershell
# Windows PowerShell
$env:TEST_DATABASE_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/lead_management_test"
.\.venv\Scripts\python.exe -m pytest -v
Remove-Item Env:TEST_DATABASE_URL
```

```bash
# macOS / Linux
TEST_DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/lead_management_test" pytest -v
```

## Using the Postman Collection

1. Open Postman and click **Import**.
2. Select `postman/lead_management_api.postman_collection.json`.
3. Ensure the server is running (`uvicorn main:app --reload`) and verify the collection variable `base_url` is set to `http://127.0.0.1:8000`.
4. Run **Create Lead** first—its post-response test script asserts `201 Created` and automatically saves the returned `id` into the `lead_id` collection variable for **Get Lead by ID**, **Update Lead (PATCH)**, and **Delete Lead**.

## Key Design Choices

- **SQLAlchemy 2.x + `values_callable` Enums:** Native PostgreSQL `lead_source` and `lead_status` enum types store human-readable values (`"WhatsApp"`, `"New"`) rather than Python member names, keeping DB state consistent with JSON payloads.
- **UUID Primary Keys (`Uuid(as_uuid=True)`):** Prevents sequential ID enumeration while leveraging PostgreSQL's native 16-byte `uuid` type.
- **Strict Partial PATCH Semantics (`LeadUpdate`):** Uses `model_dump(exclude_unset=True)` so omitted fields stay untouched, explicit `null` clears optional `email`, and explicit `null` or blank strings on required fields (`name`, `phone`, `source`, `status`) return `422`.
- **Safe Wildcard Search:** Escapes `\`, `%`, and `_` before running case-insensitive `ILIKE` matching on `name` and `phone`, ordered deterministically by `(created_at DESC, id DESC)`.
- **Safe Error Handling:** CRUD helpers roll back on `SQLAlchemyError`, and a global FastAPI handler returns a generic `500` JSON message without exposing internal stack traces or credentials.
