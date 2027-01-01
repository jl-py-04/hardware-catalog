"""Test authentication and administrator permissions without private settings or a database."""

import builtins
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace

from fastapi import HTTPException
import jwt
from pydantic import ValidationError
import pytest

import auth_models
import auth_passwords
import auth_tokens


TEST_SECRET = "test-only-auth-permissions-signing-key-2026"


def test_damaged_password_record_is_rejected():
    password = "Synthetic login test"
    stored = auth_passwords.hash_password(password)
    assert auth_passwords.verify_password(password, stored)
    assert not auth_passwords.verify_password("wrong", stored)

    truncated = stored.rsplit("$", 1)[0]
    assert auth_passwords.verify_password(password, truncated) is False


@pytest.fixture
def auth():
    """Give each test a fresh guard module and an in-memory user lookup."""
    created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    users = {
        user_id: auth_models.UserInDB(
            id=user_id,
            username=f"test_user_{user_id}",
            is_active=active,
            is_admin=admin,
            created_at=created_at,
            password_hash="test-only-password-hash",
        )
        for user_id, active, admin in (
            (101, True, False), (102, True, True), (103, False, True)
        )
    }
    lookups = []

    def get_user_by_id(user_id):
        lookups.append(user_id)
        return users.get(user_id)

    replacements = {
        "auth_config": SimpleNamespace(get_jwt_secret_key=lambda: TEST_SECRET),
        "auth_service": SimpleNamespace(get_user_by_id=get_user_by_id),
        "auth_models": auth_models,
        "auth_tokens": auth_tokens,
    }
    original_import = builtins.__import__

    def isolated_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level:
            raise ImportError("Relative imports are not supported in this test.")
        if name in replacements:
            return replacements[name]
        if name not in {"typing", "fastapi", "fastapi.security", "jwt"}:
            raise ImportError(f"Unreviewed dependency in authentication guard: {name}")
        return original_import(name, globals, locals, fromlist, level)

    # A module-local importer replaces the private boundaries without changing
    # builtins or sys.modules for the rest of the test suite.
    source_path = Path(__file__).parents[1] / "auth_dependencies.py"
    module = ModuleType("isolated_auth_permissions")
    module.__dict__["__builtins__"] = {
        **vars(builtins), "__import__": isolated_import
    }
    exec(compile(source_path.read_text(encoding="utf-8"), str(source_path), "exec"), module.__dict__)
    return SimpleNamespace(guards=module, users=users, lookups=lookups)


def assert_unauthorized(error):
    assert error.status_code == 401
    assert error.headers["WWW-Authenticate"] == "Bearer"
    assert error.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("token", [None, ""], ids=["missing", "empty"])
def test_missing_token_is_unauthorized(auth, token):
    with pytest.raises(HTTPException) as error:
        auth.guards.get_current_user(token)
    assert_unauthorized(error.value)
    assert auth.lookups == []


@pytest.mark.parametrize("kind", ["malformed", "wrong-signature", "expired"])
def test_invalid_token_is_unauthorized(auth, kind):
    if kind == "malformed":
        token = "not-a-valid-token"
    elif kind == "wrong-signature":
        token = auth_tokens.create_access_token(101, "another-test-only-signing-key-2026")
    else:
        past = datetime.now(timezone.utc) - timedelta(days=2)
        token = jwt.encode(
            {
                "sub": "101", "iat": past, "exp": past + timedelta(minutes=15),
                "iss": auth_tokens.TOKEN_ISSUER, "aud": auth_tokens.TOKEN_AUDIENCE,
            },
            TEST_SECRET,
            algorithm=auth_tokens.ALGORITHM,
        )
    with pytest.raises(HTTPException) as error:
        auth.guards.get_current_user(token)
    assert_unauthorized(error.value)
    assert auth.lookups == []


@pytest.mark.parametrize("user_id", [104, 103], ids=["missing-user", "inactive-user"])
def test_unavailable_user_is_unauthorized(auth, user_id):
    token = auth_tokens.create_access_token(user_id, TEST_SECRET)
    with pytest.raises(HTTPException) as error:
        auth.guards.get_current_user(token)
    assert_unauthorized(error.value)
    assert auth.lookups == [user_id]


@pytest.mark.parametrize("user_id", [101, 102], ids=["member", "administrator"])
def test_valid_token_returns_public_user(auth, user_id):
    token = auth_tokens.create_access_token(user_id, TEST_SECRET)
    user = auth.guards.get_current_user(token)
    assert type(user) is auth_models.UserPublic
    assert user.id == user_id
    assert user.is_admin is auth.users[user_id].is_admin
    assert "password_hash" not in user.model_dump()
    assert auth.lookups == [user_id]


def test_member_cannot_use_administrator_permission(auth):
    token = auth_tokens.create_access_token(101, TEST_SECRET)
    user = auth.guards.get_current_user(token)
    with pytest.raises(HTTPException) as error:
        auth.guards.require_admin(user)
    assert error.value.status_code == 403
    assert error.value.headers["Cache-Control"] == "no-store"


def test_administrator_permission_returns_current_user(auth):
    token = auth_tokens.create_access_token(102, TEST_SECRET)
    user = auth.guards.get_current_user(token)
    assert auth.guards.require_admin(user) is user


def test_current_permissions_are_rechecked_with_the_same_token(auth):
    token = auth_tokens.create_access_token(102, TEST_SECRET)
    first_user = auth.guards.get_current_user(token)
    assert auth.guards.require_admin(first_user) is first_user
    auth.users[102] = auth.users[102].model_copy(update={"is_admin": False})
    current_user = auth.guards.get_current_user(token)
    with pytest.raises(HTTPException) as error:
        auth.guards.require_admin(current_user)
    assert error.value.status_code == 403
    assert error.value.headers["Cache-Control"] == "no-store"
    assert auth.lookups == [102, 102]


@pytest.mark.parametrize("field,value", [("is_admin", True), ("is_active", False)])
def test_registration_rejects_privileged_fields(field, value):
    data = {"username": "test_member", "password": "test-only-password-2026"}
    assert auth_models.UserCreate.model_validate(data).username == "test_member"
    with pytest.raises(ValidationError) as error:
        auth_models.UserCreate.model_validate({**data, field: value})
    assert any(
        issue["loc"] == (field,) and issue["type"] == "extra_forbidden"
        for issue in error.value.errors()
    )