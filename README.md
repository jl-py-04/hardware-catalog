# Hardware Catalog

A Python portfolio project for browsing PC components, managing catalogue data,
and asking questions about the available hardware.

The project focuses on backend development with FastAPI, PostgreSQL and SQL.
Its Reflex interface provides category searches, account features and an
administrator area. It is a catalogue demo; purchasing and payments are outside
the project scope.

## Live demo

Explore the [live hardware catalogue](https://hardware-jl-py.dev/).

## Features

- Browse nine categories: CPUs, GPUs, motherboards, RAM, storage, power supplies,
  cases, CPU coolers and case fans.
- Search with category-specific filters, sorting and pagination.
- Register, log in and delete your own regular user account with password
  confirmation.
- Manage products through administrator-only create, replace, update and delete
  operations, including a stock-only update button in the UI.
- Ask the optional catalogue assistant for products, with references to records
  retrieved from PostgreSQL.
- Run 371 automated regression cases with pytest.

## Architecture

```text
Browser
  -> Reflex UI and server-side state
    -> FastAPI REST API
      -> PostgreSQL through Psycopg 3
      -> Groq API for the optional catalogue assistant
```

Reflex handles pages and state. Its Python HTTP clients call the separate
FastAPI application. The catalogue backend validates requests with Pydantic,
uses parameterized SQL and checks administrator permissions before writes.
Passwords are hashed with Argon2; authenticated requests use JWT bearer tokens.

## Project structure

```text
hardware_project/
|-- main.py                    # FastAPI entry point and router registration
|-- api_errors.py              # Shared API error handling
|-- *_models.py                # Request and response validation
|-- *_routes.py                # Catalogue and authentication endpoints
|-- auth_*.py                  # Authentication and permission helpers
|-- catalog_chat_*.py          # Chat validation, provider, search and service
|-- hardware_frontend/
|   |-- rxconfig.py            # Reflex configuration
|   |-- requirements.txt       # Reflex dependency
|   |-- assets/                # Logo and favicon
|   `-- hardware_frontend/     # Pages, shared components, clients and state
|-- sql/                       # Initial schema and fictional sample catalogue
|-- docs/LOCAL_SETUP.md         # Setup for a new local installation
|-- database.example.py        # Public database configuration template
|-- auth_config.example.py     # Public JWT configuration template
|-- config.example.txt         # Public settings template with blank secrets
|-- tests/                     # Backend regression tests
|-- requirements.txt           # Backend runtime dependencies
|-- requirements-dev.txt       # Test dependency
|-- pytest.ini                 # Test discovery and import configuration
|-- LICENSE
`-- THIRD_PARTY_NOTICES.md
```

## Local development

The current development environment uses Python 3.15, PostgreSQL 18 and Windows
PowerShell. The backend uses FastAPI 0.170.9, and the frontend uses Reflex 0.12.1.post1.

### New installation

Follow [Local setup](docs/LOCAL_SETUP.md) to create a new database and configure
your own private settings using the public example files. The optional SQL sample
catalogue contains fictional products and creates no user accounts.

The backend expects `database.get_db_connection()` and
`auth_config.get_jwt_secret_key()`. Keep the private local copies and their
settings outside the public repository. Existing installations can keep their
current files. The start commands below assume configuration is complete.

### Install Python dependencies

Run these commands from the project root when setting up a development
environment:

```powershell
py -3.15 -m venv .venv315
.\.venv315\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r hardware_frontend/requirements.txt
python -m pip install -r requirements-dev.txt
```

`requirements.txt` contains backend packages. The frontend requirements contain
Reflex, and `requirements-dev.txt` contains pytest. These files describe the
selected packages; they are not a complete dependency lockfile.

### Start FastAPI

From the project root, with the virtual environment active and a configured
local PostgreSQL database:

```powershell
python -m uvicorn main:app --reload --env-file .env
```

- API status: <http://127.0.0.1:8000/>
- Interactive API documentation: <http://127.0.0.1:8000/docs>

### Start Reflex

For production, set a persistent `REFLEX_SECRET_KEY` in the UI service environment.
Generate it from at least 32 random bytes, store it privately and forward the
`/_reflex/session` endpoint through the same HTTPS proxy as the frontend.

Open a second PowerShell terminal at the project root:

```powershell
.\.venv315\Scripts\Activate.ps1
Set-Location hardware_frontend
python -m reflex run --env dev
```

Open <http://localhost:3000>. The Reflex backend uses port 8001, while its
server-side clients call the catalogue API at `http://127.0.0.1:8000`.
Stop each development server with `Ctrl+C` in its terminal.

### Authentication limits

Authentication endpoints share rolling 60-second budgets in each catalogue API
process: 30 login, 10 registration and 10 account-deletion attempts. Login is
also limited to five attempts per normalized username in that window. At most
two password operations run at once.

Request bodies are limited to 16 KiB and must be read within five seconds.
Requests above an attempt or concurrency limit receive `429` with `Retry-After`.
These limits do not permanently lock or disable accounts.

The counters are held in memory and reset when the process restarts. Deploy
**one catalogue API worker and one backend instance** with this implementation.
Multiple workers or instances require a shared limiter store. These limits are
shared by visitors; they are not per-browser IP quotas.

### Optional catalogue assistant

The chat is disabled by default. To enable it, configure these settings privately
in the backend `.env` loaded by the FastAPI start command:

| Variable | Purpose |
| --- | --- |
| `CATALOG_CHAT_ENABLED` | Set to `true` to enable the provider. |
| `GROQ_API_KEY` | Your own Groq API key. |

Restart FastAPI after changing its configuration. The provider model is currently
`openai/gpt-oss-20b`, configured in `catalog_chat_provider.py`.

The service uses a validated search plan to run at most three read-only catalogue
searches and returns up to five distinct product references. It checks reference
identities against retrieved records. Questions, recent conversation history and
relevant catalogue data are sent to Groq; generated answers can still be
inaccurate. Provider availability and account limits affect the chat.

The chat admits five attempts per rolling minute and 100 per rolling 24 hours,
shared by visitors within one catalogue API process. At most two assistant
workers perform service work at once.

One shared 30-second response budget covers body handling, planning, catalogue
searches and answer generation. JSON bodies must arrive within five seconds and
are limited to 40,000 bytes. Catalogue SELECT statements run in read-only
transactions with a timeout of at most five seconds, reduced to the remaining
budget with a minimum of one millisecond.

A response timeout cannot force-stop an arbitrary synchronous database call.
Its work slot stays occupied until the actual worker finishes. The deployment
rule above also applies to chat: use one catalogue API worker and one backend
instance. Counters reset on restart; these limits are not a persistent global
spending cap.

## API overview

Catalogue resources:

```text
cpus, gpus, motherboards, ram, storage, power-supplies,
cases, cpu-coolers, case-fans
```

| Method and path | Purpose | Access |
| --- | --- | --- |
| `GET /` | API status | Public |
| `GET /{resource}` | List category records | Public |
| `GET /{resource}/{id}` | Load one record | Public |
| `GET /{resource}/search/combined` | Filter, sort and paginate | Public |
| `POST /{resource}` | Create a product | Admin |
| `PUT /{resource}/{id}` | Replace product details | Admin |
| `PATCH /{resource}/{id}` | Partially update product fields, including stock | Admin |
| `DELETE /{resource}/{id}` | Delete a product | Admin |
| `POST /auth/register` | Create a regular user account | Public |
| `POST /auth/login` | Log in | Public |
| `GET /auth/me` | Load the current account | Signed-in user |
| `DELETE /auth/me` | Delete an eligible own account | Signed-in user |
| `POST /chat` | Ask a catalogue question | Public, when enabled |

Combined search uses `limit` and `offset`; the default page size is 20. The
collection endpoint returns all category records. See `/docs` for exact fields,
validation rules and response schemas. Administrator and protected demo accounts
are excluded from self-service deletion.

## Tests

Run the full suite from the project root with the virtual environment active:

```powershell
python -m pytest -q
```

Run a single test file:

```powershell
python -m pytest tests/test_auth_permissions.py -v
```

| Test file | Cases | Focus |
| --- | ---: | --- |
| `test_catalog_models.py` | 198 | Catalogue input validation and stock-only payloads |
| `test_auth_permissions.py` | 14 | Tokens, user/admin access and registration fields |
| `test_api_errors.py` | 8 | Safe API error responses |
| `test_catalog_chat.py` | 16 | Isolated provider/service and product-reference checks |
| `test_cpu_resources.py` | 14 | Database resource cleanup on CPU failures |
| `test_auth_limits.py` | 18 | Rolling quotas, bounded counters and concurrent work permits |
| `test_auth_routes.py` | 24 | Authentication request limits, safe errors, body bounds and cancellation |
| `test_catalog_chat_deadline.py` | 9 | Shared request budget across planning, searches and answers |
| `test_catalog_chat_provider_deadline.py` | 8 | Total provider-stream deadline and cleanup without live calls |
| `test_catalog_chat_route_limits.py` | 23 | Rolling quotas, bounded bodies and worker ownership during timeout or cancellation |
| `test_catalog_chat_search_deadline.py` | 39 | Read-only statement budgets and resource cleanup, including combined failures |
| **Total** | **371** | |

The regression tests use fakes and mock transports. They do not require a live
PostgreSQL database or a Groq key, and they do not cover every browser flow,
real database integration or generated answer. Local browser checks are separate.

## License and acknowledgements

This project is licensed under the [MIT License](LICENSE).
Dependencies retain their own licenses; see
[Third-party notices](THIRD_PARTY_NOTICES.md).

This project was developed with AI assistance.

Author: [jl-py-04](https://github.com/jl-py-04).