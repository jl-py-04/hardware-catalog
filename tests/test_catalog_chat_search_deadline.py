"""Read-only chat searches respect a shared budget and close fake DB resources."""

import importlib.util
from pathlib import Path
import stat
import sys
from types import ModuleType, SimpleNamespace

import pytest

import catalog_chat_deadline as deadlines
from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded
from catalog_chat_models import CatalogSearchRequest


PRIVATE_MARKER = "SYNTHETIC_DATABASE_DETAIL_MUST_NOT_ESCAPE"


def checked_search_source():
    path = Path(__file__).absolute().parents[1] / "catalog_chat_search.py"
    if any(part.lower().startswith(".env") or part.lower().endswith(".env")
           or ".env." in part.lower() for part in path.parts):
        raise RuntimeError("Environment paths excluded before metadata")
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise RuntimeError("Reparse point excluded")
    return path


@pytest.fixture
def search(monkeypatch):
    state = SimpleNamespace(
        now=0.0, events=[], statements=[], failures={}, expire_after=None,
        advance_after={}, connection_acquired=False, cursor_acquired=False,
        transaction_error=None,
        rows=[(7, "Test GPU category", "Synthetic vendor", "Synthetic GPU", 120.0, 4, 12, 160)],
    )
    monkeypatch.setattr(deadlines, "monotonic", lambda: state.now)

    def emit(phase):
        state.events.append(phase)
        if phase in state.failures:
            raise state.failures[phase]
        if state.expire_after == phase:
            state.now = 100.0
        if phase in state.advance_after:
            state.now = state.advance_after[phase]

    class Cursor:
        def execute(self, statement, parameters=None):
            state.statements.append((statement, parameters))
            phase = "read_only" if statement == "SET TRANSACTION READ ONLY" else (
                "timeout" if statement.startswith("SELECT set_config(") else "select"
            )
            emit(phase)

        def fetchall(self):
            emit("fetch")
            return state.rows

        def close(self):
            emit("cursor_close")

    class Transaction:
        def __enter__(self):
            emit("transaction_enter")
            return self

        def __exit__(self, error_type, error, traceback):
            state.transaction_error = error_type
            emit("transaction_exit")
            return False

    class Connection:
        def transaction(self):
            emit("transaction")
            return Transaction()

        def cursor(self):
            emit("cursor")
            state.cursor_acquired = True
            return Cursor()

        def close(self):
            emit("connection_close")

    def connect():
        emit("connect")
        state.connection_acquired = True
        return Connection()

    database = ModuleType("database")
    database.get_db_connection = connect
    # This injection precedes loading the public source. No private database
    # configuration or real database driver is imported by these tests.
    monkeypatch.setitem(sys.modules, "database", database)
    spec = importlib.util.spec_from_file_location("isolated_catalog_chat_search_deadline", checked_search_source())
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    state.module, state.emit = module, emit
    return state


def assert_owned_resources_closed(state):
    assert state.events.count("cursor_close") == int(state.cursor_acquired)
    assert state.events.count("connection_close") == int(state.connection_acquired)


def test_results_and_bound_filter_parameters_are_preserved_in_read_only_transaction(search):
    request = CatalogSearchRequest(
        resource="gpus", manufacturer="x%' OR 1=1 --_", model="test!%",
        min_price=10.0, max_price=500.0, in_stock_only=True, item_ids=[7, 8], limit=2,
    )
    result = search.module.search_catalog(request, deadline=ChatDeadline(20.0))
    assert len(result) == 1
    assert result[0].model_dump() == {
        "resource": "gpus", "id": 7, "category": "Test GPU category",
        "manufacturer": "Synthetic vendor", "model": "Synthetic GPU", "price": 120.0,
        "stock": 4, "specifications": {"vram_gb": 12, "power_watts": 160},
    }
    assert search.statements[0] == ("SET TRANSACTION READ ONLY", None)
    assert search.statements[1] == ("SELECT set_config('statement_timeout', %s, true)", ("5000ms",))
    query, parameters = search.statements[2]
    assert "FROM public.gpus" in query and "stock > 0" in query and "id = ANY(%s)" in query
    assert request.manufacturer not in query and request.model not in query
    assert parameters == ["%x!%' OR 1=1 --!_%", "%test!!!%%", 10.0, 500.0, [7, 8], 2]
    assert search.events.index("transaction_enter") < search.events.index("read_only") < search.events.index("select")
    assert search.events.index("cursor_close") < search.events.index("transaction_exit") < search.events.index("connection_close")
    assert search.transaction_error is None
    assert_owned_resources_closed(search)


@pytest.mark.parametrize(("remaining", "expected_ms"), [(20.0, 5000), (2.3456, 2345), (0.0004, 1)])
def test_statement_timeout_is_capped_by_budget_and_never_disables_it(search, remaining, expected_ms):
    search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(remaining))
    assert search.statements[1][1] == (str(expected_ms) + "ms",)
    assert_owned_resources_closed(search)


def test_time_spent_acquiring_resources_reduces_statement_budget(search):
    search.advance_after["read_only"] = 4.25
    search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(5.0))
    assert search.statements[1][1] == ("750ms",)
    assert_owned_resources_closed(search)


def test_expired_budget_stops_before_database_connection(search):
    with pytest.raises(ChatDeadlineExceeded):
        search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(0.0))
    assert search.events == search.statements == []


@pytest.mark.parametrize("phase", [
    "connect", "cursor", "read_only", "timeout", "select", "fetch",
    "transaction_exit", "connection_close", "row_conversion",
])
def test_expiry_between_search_stages_returns_no_results_and_closes_owned_resources(search, phase):
    search.expire_after = phase
    if phase == "row_conversion":
        values = search.rows[0]

        class Row:
            def __iter__(self):
                yield from values
                search.emit("row_conversion")

        search.rows = [Row()]
    with pytest.raises(ChatDeadlineExceeded) as caught:
        search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(5.0))
    assert str(caught.value) == "The catalog assistant took too long to respond."
    assert_owned_resources_closed(search)


def test_statement_cancellation_is_reported_as_deadline_without_database_details(search):
    class QueryCancelled(RuntimeError):
        sqlstate = "57014"

    search.failures["select"] = QueryCancelled(PRIVATE_MARKER)
    with pytest.raises(ChatDeadlineExceeded) as caught:
        search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(5.0))
    assert PRIVATE_MARKER not in str(caught.value)
    assert "fetch" not in search.events
    assert_owned_resources_closed(search)


@pytest.mark.parametrize("phase", [
    "connect", "transaction_enter", "cursor", "read_only", "timeout",
    "select", "fetch", "cursor_close", "transaction_exit", "connection_close",
])
def test_database_failure_is_safe_and_attempts_all_owned_cleanup(search, phase):
    search.failures[phase] = RuntimeError(PRIVATE_MARKER)
    with pytest.raises(search.module.CatalogSearchError) as caught:
        search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(5.0))
    assert str(caught.value) == "Catalog search is temporarily unavailable."
    assert PRIVATE_MARKER not in str(caught.value)
    assert_owned_resources_closed(search)


@pytest.mark.parametrize(("primary", "cleanup_phases"), [
    ("deadline", ("cursor_close",)),
    ("deadline", ("transaction_exit",)),
    ("deadline", ("connection_close",)),
    ("deadline", ("cursor_close", "transaction_exit", "connection_close")),
    ("query_cancelled", ("cursor_close",)),
    ("query_cancelled", ("transaction_exit",)),
    ("query_cancelled", ("connection_close",)),
    ("query_cancelled", ("cursor_close", "transaction_exit", "connection_close")),
    ("after_connect", ("connection_close",)),
    ("after_cursor", ("cursor_close",)),
    ("after_cursor", ("transaction_exit",)),
    ("after_cursor", ("connection_close",)),
    ("after_cursor", ("cursor_close", "transaction_exit", "connection_close")),
])
def test_cleanup_failure_preserves_primary_deadline_and_attempts_all_cleanup(search, primary, cleanup_phases):
    class QueryCancelled(RuntimeError):
        sqlstate = "57014"

    if primary == "deadline":
        search.failures["select"] = ChatDeadlineExceeded("The catalog assistant took too long to respond.")
    elif primary == "query_cancelled":
        search.failures["select"] = QueryCancelled(PRIVATE_MARKER)
    else:
        search.expire_after = "connect" if primary == "after_connect" else "cursor"
    for phase in cleanup_phases:
        search.failures[phase] = RuntimeError(PRIVATE_MARKER)

    with pytest.raises(ChatDeadlineExceeded) as caught:
        search.module.search_catalog(CatalogSearchRequest(resource="gpus"), deadline=ChatDeadline(5.0))
    assert str(caught.value) == "The catalog assistant took too long to respond."
    assert PRIVATE_MARKER not in str(caught.value)
    assert_owned_resources_closed(search)