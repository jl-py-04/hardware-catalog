"""Test CPU resource cleanup after database failures using in-memory fakes."""

import builtins
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

import cpu_models


CPU_HANDLERS = [
    "get_cpus", "get_cpu", "search_combined", "add_cpu",
    "replace_cpu", "patch_cpu", "delete_cpu",
]
CPU_DATA = {
    "category": "Test CPU",
    "manufacturer": "Test vendor",
    "model": "Test model",
    "price": 125.5,
    "stock": 3,
}


class SyntheticDbError(RuntimeError):
    """Identify the exact failure injected by a test."""


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.execute_calls = 0
        self.close_calls = 0

    def execute(self, _query, _parameters=None):
        self.execute_calls += 1
        raise self.connection.error

    def close(self):
        self.close_calls += 1


class FakeConnection:
    def __init__(self, failure):
        self.failure = failure
        self.error = SyntheticDbError(f"Injected {failure} failure")
        self.factory_calls = 0
        self.cursor_calls = 0
        self.close_calls = 0
        self.commit_calls = 0
        self.cursor_instance = None

    def cursor(self):
        self.cursor_calls += 1
        if self.failure == "cursor_creation":
            raise self.error
        self.cursor_instance = FakeCursor(self)
        return self.cursor_instance

    def commit(self):
        self.commit_calls += 1
        raise AssertionError("Commit must not be reached after the injected failure.")

    def close(self):
        self.close_calls += 1


@pytest.fixture
def load_cpu_routes():
    """Load the public router with local replacements for its private boundaries."""
    def load(connection):
        def get_db_connection():
            connection.factory_calls += 1
            return connection

        def unexpected_conversion(_row):
            raise AssertionError("Result conversion must not follow the injected failure.")

        replacements = {
            "database": SimpleNamespace(get_db_connection=get_db_connection),
            "auth_dependencies": SimpleNamespace(require_admin=lambda: None),
            "cpu_models": cpu_models,
            "utils": SimpleNamespace(row_to_cpu=unexpected_conversion),
        }
        original_import = builtins.__import__

        def isolated_import(name, globals=None, locals=None, fromlist=(), level=0):
            if level:
                raise ImportError("Relative imports are not supported in this test.")
            if name in replacements:
                return replacements[name]
            if name not in {"contextlib", "typing", "fastapi"}:
                raise ImportError(f"Unreviewed dependency in CPU router: {name}")
            return original_import(name, globals, locals, fromlist, level)

        source_path = Path(__file__).parents[1] / "cpu_routes.py"
        module = ModuleType("isolated_cpu_resources")
        module.__dict__["__builtins__"] = {
            **vars(builtins), "__import__": isolated_import
        }
        exec(
            compile(source_path.read_text(encoding="utf-8"), str(source_path), "exec"),
            module.__dict__,
        )
        return module

    return load


def call_cpu_handler(module, handler):
    """Supply valid values so every case reaches its intended database boundary."""
    arguments = {"cpu_id": 101}
    if handler == "get_cpus":
        arguments = {}
    elif handler == "add_cpu":
        arguments = {"cpu": cpu_models.CPUCreate.model_validate(CPU_DATA)}
    elif handler == "replace_cpu":
        arguments["cpu"] = cpu_models.CPUReplace.model_validate(CPU_DATA)
    elif handler == "patch_cpu":
        arguments["cpu"] = cpu_models.CPUUpdate.model_validate({"stock": 0})
    elif handler == "search_combined":
        # Direct calls need ordinary values instead of FastAPI's Query defaults.
        arguments = {
            "category": None,
            "manufacturer": None,
            "model": None,
            "socket": None,
            "min_cores": None,
            "max_price": None,
            "min_price": None,
            "min_stock": None,
            "in_stock_only": False,
            "out_of_stock_only": False,
            "sort_by": None,
            "sort_order": None,
            "limit": 20,
            "offset": 0,
        }
    return getattr(module, handler)(**arguments)


@pytest.mark.parametrize("handler", CPU_HANDLERS)
@pytest.mark.parametrize("failure", ["cursor_creation", "execute"])
def test_cpu_resources_close_after_database_failure(load_cpu_routes, handler, failure):
    connection = FakeConnection(failure)
    module = load_cpu_routes(connection)

    with pytest.raises(SyntheticDbError) as error:
        call_cpu_handler(module, handler)

    assert error.value is connection.error
    assert connection.factory_calls == 1
    assert connection.cursor_calls == 1
    assert connection.close_calls == 1
    assert connection.commit_calls == 0
    if failure == "cursor_creation":
        assert connection.cursor_instance is None
    else:
        assert connection.cursor_instance.execute_calls == 1
        assert connection.cursor_instance.close_calls == 1