# Local setup for a new installation

These instructions create a separate local development database. The sample
catalogue is fictional. Existing installations can keep their current database
and private configuration; the example files do not change them automatically.

## Prerequisites

- Python 3.15 and PostgreSQL 18 for the documented development environment.
- PostgreSQL command-line tools available on your PATH, or pgAdmin for creating
  the role/database and opening the SQL files in its Query Tool.
- The Python dependencies listed in the root README.

## 1. Create a database and login role

Use pgAdmin or PostgreSQL administration tools to create a dedicated login role
named `hardware_catalog_app` with your own password. Create a new empty database
named `hardware_catalog_demo`, owned by that role.

The role only needs to own this development database; it does not need to be a
PostgreSQL superuser. The names are examples and may be changed consistently.

## 2. Create the tables and optional sample catalogue

From the repository root, connect explicitly to the new database:

```powershell
psql -h 127.0.0.1 -p 5432 -U hardware_catalog_app -W -d hardware_catalog_demo -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -h 127.0.0.1 -p 5432 -U hardware_catalog_app -W -d hardware_catalog_demo -v ON_ERROR_STOP=1 -f sql/sample_data.sql
```

`-W` requests your database password interactively. Alternatively, open each SQL
file in pgAdmin's Query Tool for the new database and execute them in that order.

`schema.sql` creates ten tables. It is an initial schema, not a migration: an
existing table causes the transaction to fail instead of being overwritten.
`sample_data.sql` adds two illustrative products per category and requires all
nine catalogue tables to be empty. It creates no user accounts or passwords.
The sample data is optional; administrator features can add products later.

## 3. Create your private configuration files

The repository includes these public templates:

| Template | Private local filename | Purpose |
| --- | --- | --- |
| `database.example.py` | `database.py` | PostgreSQL connection helper |
| `auth_config.example.py` | `auth_config.py` | JWT signing-key helper |
| `config.example.txt` | `.env` | Your local settings and secrets |

For a new checkout where those destination files do not already exist, copy the
templates to the private filenames. Existing installations should keep their
current files. The actual private configuration files are excluded by gitignore.

Fill the private `.env` with your own settings:

- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`: the new database details.
- `JWT_SECRET_KEY`: a unique randomly generated signing key, at least 32 UTF-8
  bytes long.
- `CATALOG_CHAT_ENABLED` and `GROQ_API_KEY`: optional chat settings.

These variable names belong to the example modules. They do not describe the
private settings of another installation. Use dotenv quoting for values that
contain spaces or `#`.

Generate a signing key locally in your own terminal:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Save that output privately as `JWT_SECRET_KEY`. Keep the blank secret fields in
the public template. A missing database password or signing key causes a fixed
configuration error; the examples contain no shared default credentials.

## 4. Start the application

From the repository root with the virtual environment active:

```powershell
python -m uvicorn main:app --reload --env-file .env
```

In a second terminal at the repository root:

```powershell
.\.venv315\Scripts\Activate.ps1
Set-Location hardware_frontend
python -m reflex run --env dev
```

Open <http://localhost:3000>. FastAPI documentation is at
<http://127.0.0.1:8000/docs>. The chat starts disabled; enable it privately only
after configuring your own Groq API key.

## Accounts and administrator access

Register your own account through the Account page. Registration creates regular
members. No administrator or shared demo login is installed by the SQL files.

For administrator features, the database owner can promote their own registered
account through trusted database maintenance. Keep that action outside public
registration and verify the selected username before changing `is_admin`.
The username `learning_demo` is reserved for the project's protected demo account;
use another username for a normal personal account.

This setup covers local development. Hosting, HTTPS, deployment secrets and
deployment-specific configuration remain part of the publication work. See the
root README for the current authentication limits, chat quotas and provider
deadline.