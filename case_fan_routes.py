"""Case fan catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from case_fan_models import (
    CaseFan,
    CaseFanCreate,
    CaseFanReplace,
    CaseFanUpdate,
    CaseFanSearchResponse,
)
from utils import row_to_case_fan


router = APIRouter(prefix="/case-fans", tags=["Case Fans"])


@router.get("", response_model=list[CaseFan])
def get_case_fans():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, size_mm, max_rpm, pwm
                FROM case_fans
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_case_fan(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=CaseFan,
    dependencies=[Depends(require_admin)],
)
def add_case_fan(case_fan: CaseFanCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO case_fans (
                    category, manufacturer, model, price, stock,
                    size_mm, max_rpm, pwm
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, size_mm, max_rpm, pwm
                """,
                (
                    case_fan.category,
                    case_fan.manufacturer,
                    case_fan.model,
                    case_fan.price,
                    case_fan.stock,
                    case_fan.size_mm,
                    case_fan.max_rpm,
                    case_fan.pwm
                )
            )
            row = cursor.fetchone()

    return row_to_case_fan(row)


@router.get("/{case_fan_id}", response_model=CaseFan)
def get_case_fan(case_fan_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, size_mm, max_rpm, pwm
                FROM case_fans
                WHERE id = %s
                """,
                (case_fan_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Case fan not found"
        )

    return row_to_case_fan(row)


@router.put(
    "/{case_fan_id}",
    response_model=CaseFan,
    dependencies=[Depends(require_admin)],
)
def replace_case_fan(
    case_fan_id: int,
    case_fan: CaseFanReplace
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE case_fans
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    size_mm = %s,
                    max_rpm = %s,
                    pwm = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, size_mm, max_rpm, pwm
                """,
                (
                    case_fan.category,
                    case_fan.manufacturer,
                    case_fan.model,
                    case_fan.price,
                    case_fan.stock,
                    case_fan.size_mm,
                    case_fan.max_rpm,
                    case_fan.pwm,
                    case_fan_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Case fan not found"
                )

    return row_to_case_fan(row)


@router.patch(
    "/{case_fan_id}",
    response_model=CaseFan,
    dependencies=[Depends(require_admin)],
)
def patch_case_fan(
    case_fan_id: int,
    case_fan: CaseFanUpdate
):
    updates = case_fan.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    assignments = ", ".join(
        f"{field} = %s" for field in updates
    )
    values = list(updates.values())
    values.append(case_fan_id)

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE case_fans
                SET {assignments}
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, size_mm, max_rpm, pwm
                """,
                values
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Case fan not found"
                )

    return row_to_case_fan(row)


@router.delete(
    "/{case_fan_id}",
    response_model=CaseFan,
    dependencies=[Depends(require_admin)],
)
def delete_case_fan(case_fan_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM case_fans
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, size_mm, max_rpm, pwm
                """,
                (case_fan_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Case fan not found"
                )

    return row_to_case_fan(row)


@router.get("/search/combined", response_model=CaseFanSearchResponse)
def search_case_fans(
    manufacturer: str | None = None,
    model: str | None = None,
    size_mm: int | None = Query(default=None, ge=1),
    min_rpm: int | None = Query(default=None, ge=1),
    max_rpm: int | None = Query(default=None, ge=1),
    pwm: bool | None = None,
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id",
        "price",
        "stock",
        "manufacturer",
        "model",
        "size_mm",
        "max_rpm",
    ] = "id",
    sort_order: Literal["asc", "desc"] = "asc",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=400,
            detail="min_price cannot be greater than max_price"
        )

    if (
        min_rpm is not None
        and max_rpm is not None
        and min_rpm > max_rpm
    ):
        raise HTTPException(
            status_code=400,
            detail="min_rpm cannot be greater than max_rpm"
        )

    conditions = []
    params = []

    if manufacturer is not None:
        conditions.append("manufacturer ILIKE %s")
        params.append(f"%{manufacturer.strip()}%")

    if model is not None:
        conditions.append("model ILIKE %s")
        params.append(f"%{model.strip()}%")

    if size_mm is not None:
        conditions.append("size_mm = %s")
        params.append(size_mm)

    if min_rpm is not None:
        conditions.append("max_rpm >= %s")
        params.append(min_rpm)

    if max_rpm is not None:
        conditions.append("max_rpm <= %s")
        params.append(max_rpm)

    if pwm is not None:
        conditions.append("pwm = %s")
        params.append(pwm)

    if min_price is not None:
        conditions.append("price >= %s")
        params.append(min_price)

    if max_price is not None:
        conditions.append("price <= %s")
        params.append(max_price)

    if in_stock_only:
        conditions.append("stock > 0")

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    sort_columns = {
        "id": "id",
        "price": "price",
        "stock": "stock",
        "manufacturer": "manufacturer",
        "model": "model",
        "size_mm": "size_mm",
        "max_rpm": "max_rpm",
    }
    sort_directions = {
        "asc": "ASC",
        "desc": "DESC",
    }

    order_clause = (
        f"{sort_columns[sort_by]} "
        f"{sort_directions[sort_order]} NULLS LAST"
    )

    if sort_by != "id":
        order_clause += ", id ASC"

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT COUNT(*) FROM case_fans{where_clause}",
                params
            )
            total = cursor.fetchone()[0]

            cursor.execute(
                f"""
                SELECT id, category, manufacturer, model,
                       price, stock, size_mm, max_rpm, pwm
                FROM case_fans
                {where_clause}
                ORDER BY {order_clause}
                LIMIT %s OFFSET %s
                """,
                params + [limit, offset]
            )
            rows = cursor.fetchall()

    results = [row_to_case_fan(row) for row in rows]
    has_more = offset + len(results) < total

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "page": offset // limit + 1,
        "total_pages": (total + limit - 1) // limit,
        "has_more": has_more,
        "next_offset": offset + limit if has_more else None,
        "previous_offset": max(offset - limit, 0) if offset > 0 else None,
        "results": results
    }