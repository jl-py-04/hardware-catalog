"""Motherboard catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from motherboard_models import (
    Motherboard,
    MotherboardCreate,
    MotherboardReplace,
    MotherboardUpdate,
    MotherboardSearchResponse
)
from utils import row_to_motherboard


router = APIRouter(prefix="/motherboards", tags=["Motherboards"])


@router.get("", response_model=list[Motherboard])
def get_motherboards():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, socket, chipset,
                       form_factor, memory_type,
                       memory_slots, max_memory_gb
                FROM motherboards
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_motherboard(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=Motherboard,
    dependencies=[Depends(require_admin)],
)
def add_motherboard(motherboard: MotherboardCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO motherboards (
                    category, manufacturer, model, price, stock,
                    socket, chipset, form_factor, memory_type,
                    memory_slots, max_memory_gb
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, socket, chipset,
                          form_factor, memory_type,
                          memory_slots, max_memory_gb
                """,
                (
                    motherboard.category,
                    motherboard.manufacturer,
                    motherboard.model,
                    motherboard.price,
                    motherboard.stock,
                    motherboard.socket,
                    motherboard.chipset,
                    motherboard.form_factor,
                    motherboard.memory_type,
                    motherboard.memory_slots,
                    motherboard.max_memory_gb
                )
            )
            row = cursor.fetchone()

    return row_to_motherboard(row)


@router.get("/{motherboard_id}", response_model=Motherboard)
def get_motherboard(motherboard_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, socket, chipset,
                       form_factor, memory_type,
                       memory_slots, max_memory_gb
                FROM motherboards
                WHERE id = %s
                """,
                (motherboard_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Motherboard not found"
        )

    return row_to_motherboard(row)


@router.put(
    "/{motherboard_id}",
    response_model=Motherboard,
    dependencies=[Depends(require_admin)],
)
def replace_motherboard(
    motherboard_id: int,
    motherboard: MotherboardReplace
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE motherboards
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    socket = %s,
                    chipset = %s,
                    form_factor = %s,
                    memory_type = %s,
                    memory_slots = %s,
                    max_memory_gb = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, socket, chipset,
                          form_factor, memory_type,
                          memory_slots, max_memory_gb
                """,
                (
                    motherboard.category,
                    motherboard.manufacturer,
                    motherboard.model,
                    motherboard.price,
                    motherboard.stock,
                    motherboard.socket,
                    motherboard.chipset,
                    motherboard.form_factor,
                    motherboard.memory_type,
                    motherboard.memory_slots,
                    motherboard.max_memory_gb,
                    motherboard_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Motherboard not found"
                )

    return row_to_motherboard(row)


@router.patch(
    "/{motherboard_id}",
    response_model=Motherboard,
    dependencies=[Depends(require_admin)],
)
def patch_motherboard(
    motherboard_id: int,
    motherboard: MotherboardUpdate
):
    update_data = motherboard.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields to update"
        )

    set_parts = []
    values = []

    for field, value in update_data.items():
        set_parts.append(f"{field} = %s")
        values.append(value)

    values.append(motherboard_id)

    query = f"""
        UPDATE motherboards
        SET {", ".join(set_parts)}
        WHERE id = %s
        RETURNING id, category, manufacturer, model,
                  price, stock, socket, chipset,
                  form_factor, memory_type,
                  memory_slots, max_memory_gb
    """

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Motherboard not found"
                )

    return row_to_motherboard(row)


@router.delete(
    "/{motherboard_id}",
    response_model=Motherboard,
    dependencies=[Depends(require_admin)],
)
def delete_motherboard(motherboard_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM motherboards
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, socket, chipset,
                          form_factor, memory_type,
                          memory_slots, max_memory_gb
                """,
                (motherboard_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Motherboard not found"
                )

    return row_to_motherboard(row)


@router.get("/search/combined", response_model=MotherboardSearchResponse)
def search_motherboards(
    manufacturer: str | None = None,
    model: str | None = None,
    socket: str | None = Query(default=None, min_length=1, max_length=30),
    chipset: str | None = Query(default=None, min_length=1, max_length=50),
    form_factor: str | None = Query(default=None, min_length=1, max_length=30),
    memory_type: str | None = Query(default=None, min_length=1, max_length=20),
    min_memory_slots: int | None = Query(default=None, ge=1),
    min_max_memory_gb: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id", "price", "stock", "manufacturer", "model",
        "memory_slots", "max_memory_gb"
    ] = "id",
    sort_order: Literal["asc", "desc"] = "asc",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    if min_price is not None and max_price is not None:
        if min_price > max_price:
            raise HTTPException(
                status_code=400,
                detail="min_price cannot be greater than max_price"
            )

    conditions = []
    values = []

    if manufacturer is not None:
        conditions.append("manufacturer ILIKE %s")
        values.append(f"%{manufacturer.strip()}%")

    if model is not None:
        conditions.append("model ILIKE %s")
        values.append(f"%{model.strip()}%")

    exact_filters = {
        "socket": socket,
        "chipset": chipset,
        "form_factor": form_factor,
        "memory_type": memory_type
    }

    for column, value in exact_filters.items():
        if value is not None:
            conditions.append(f"LOWER({column}) = LOWER(%s)")
            values.append(value.strip())

    if min_memory_slots is not None:
        conditions.append("memory_slots >= %s")
        values.append(min_memory_slots)

    if min_max_memory_gb is not None:
        conditions.append("max_memory_gb >= %s")
        values.append(min_max_memory_gb)

    if min_price is not None:
        conditions.append("price >= %s")
        values.append(min_price)

    if max_price is not None:
        conditions.append("price <= %s")
        values.append(max_price)

    if in_stock_only:
        conditions.append("stock > 0")

    where_clause = ""
    if conditions:
        where_clause = " WHERE " + " AND ".join(conditions)

    count_query = "SELECT COUNT(*) FROM motherboards" + where_clause

    query = """
        SELECT id, category, manufacturer, model,
               price, stock, socket, chipset,
               form_factor, memory_type,
               memory_slots, max_memory_gb
        FROM motherboards
    """ + where_clause

    query += f" ORDER BY {sort_by} {sort_order.upper()} NULLS LAST"
    if sort_by != "id":
        query += ", id ASC"
    query += " LIMIT %s OFFSET %s"

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(count_query, values)
            total = cursor.fetchone()[0]

            cursor.execute(query, values + [limit, offset])
            rows = cursor.fetchall()

    results = [row_to_motherboard(row) for row in rows]
    has_more = offset + len(results) < total

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "page": (offset // limit) + 1,
        "total_pages": (total + limit - 1) // limit,
        "has_more": has_more,
        "next_offset": offset + limit if has_more else None,
        "previous_offset": max(offset - limit, 0) if offset > 0 else None,
        "results": results
    }