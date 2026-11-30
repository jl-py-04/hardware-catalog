"""User lookup, authentication, registration, and account deletion services."""

from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from auth_models import UserCreate, UserInDB, UserPublic
from auth_passwords import hash_password, verify_password
from database import get_db_connection


class UsernameAlreadyExistsError(Exception):
    pass


def get_user_by_username(username: str) -> UserInDB | None:
    normalized_username = username.strip().lower()

    with get_db_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash,
                       is_active, is_admin, created_at
                FROM public.users
                WHERE username = %s
                """,
                (normalized_username,),
            )
            row = cursor.fetchone()

    if row is None:
        return None

    return UserInDB.model_validate(row)


def get_user_by_id(user_id: int) -> UserInDB | None:
    with get_db_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash,
                       is_active, is_admin, created_at
                FROM public.users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()

    if row is None:
        return None

    return UserInDB.model_validate(row)


def create_user(user_data: UserCreate) -> UserPublic:
    password_hash = hash_password(user_data.password.get_secret_value())

    try:
        with get_db_connection() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO public.users (
                        username, password_hash, is_active, is_admin
                    )
                    VALUES (%s, %s, TRUE, FALSE)
                    RETURNING id, username, is_active, is_admin, created_at
                    """,
                    (user_data.username, password_hash),
                )
                row = cursor.fetchone()
                created_user = UserPublic.model_validate(row)
    except UniqueViolation as error:
        if error.diag.constraint_name == "users_username_unique":
            raise UsernameAlreadyExistsError("Username is already taken") from None
        raise

    return created_user


def authenticate_user(username: str, password: str) -> UserPublic | None:
    user = get_user_by_username(username)
    stored_hash = (
        user.password_hash.get_secret_value() if user is not None else None
    )
    password_matches = verify_password(password, stored_hash)

    if user is None or not password_matches or not user.is_active:
        return None

    return UserPublic.model_validate(user.model_dump())


PROTECTED_DEMO_USERNAME = "learning_demo"


class AccountDeletionNotAllowedError(Exception):
    pass


class InvalidCurrentPasswordError(Exception):
    pass


def delete_own_account(user_id: int, current_password: str) -> None:
    with get_db_connection() as connection:
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """
                SELECT id, username, password_hash,
                       is_active, is_admin, created_at
                FROM public.users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()

            if row is None:
                raise AccountDeletionNotAllowedError("Account deletion is not allowed.")

            user = UserInDB.model_validate(row)
            if (
                not user.is_active
                or user.is_admin
                or user.username == PROTECTED_DEMO_USERNAME
            ):
                raise AccountDeletionNotAllowedError("Account deletion is not allowed.")

            stored_hash = user.password_hash.get_secret_value()
            if not verify_password(current_password, stored_hash):
                raise InvalidCurrentPasswordError("Current password is incorrect.")

            cursor.execute(
                """
                DELETE FROM public.users
                WHERE id = %s
                  AND is_active = TRUE
                  AND is_admin = FALSE
                  AND username <> %s
                  AND password_hash = %s
                RETURNING id
                """,
                (user_id, PROTECTED_DEMO_USERNAME, stored_hash),
            )
            if cursor.fetchone() is None:
                raise AccountDeletionNotAllowedError("Account deletion is not allowed.")