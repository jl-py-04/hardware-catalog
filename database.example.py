"""PostgreSQL connection configuration for a new local installation."""

from os import getenv

import psycopg


def _required_setting(name: str, *, preserve_spaces: bool = False) -> str:
    value = getenv(name, "")
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise RuntimeError("Database configuration is missing or invalid.")
    return value if preserve_spaces else value.strip()


def get_db_connection() -> psycopg.Connection:
    """Open one connection; callers own transactions and closing."""
    host = _required_setting("PGHOST")
    database = _required_setting("PGDATABASE")
    user = _required_setting("PGUSER")
    password = _required_setting("PGPASSWORD", preserve_spaces=True)
    port_value = getenv("PGPORT", "5432")
    if not isinstance(port_value, str):
        raise RuntimeError("Database configuration is missing or invalid.")
    port_text = port_value.strip()
    if not 1 <= len(port_text) <= 5 or not port_text.isascii() or not port_text.isdecimal():
        raise RuntimeError("Database configuration is missing or invalid.")
    port = int(port_text)
    if not 1 <= port <= 65535:
        raise RuntimeError("Database configuration is missing or invalid.")

    try:
        # Default tuple rows are required by the catalogue row converters.
        # Authentication selects dict_row explicitly on its own cursors.
        return psycopg.connect(
            host=host,
            port=port,
            dbname=database,
            user=user,
            password=password,
            connect_timeout=5,
        )
    except psycopg.Error:
        raise RuntimeError("Database connection failed.") from None