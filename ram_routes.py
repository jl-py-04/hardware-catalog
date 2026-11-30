"""RAM catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from ram_models import RAM, RAMCreate, RAMReplace, RAMUpdate, RAMSearchResponse
from utils import row_to_ram


router = APIRouter(prefix="/ram", tags=["RAM"])


@router.get("", response_model=list[RAM])
def get_ram():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, memory_type,
                       capacity_gb, speed_mts, modules
                FROM ram
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_ram(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=RAM,
    dependencies=[Depends(require_admin)],
)
def add_ram(ram: RAMCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ram (
                    category, manufacturer, model, price, stock,
                    memory_type, capacity_gb, speed_mts, modules
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, memory_type,
                          capacity_gb, speed_mts, modules
                """,
                (
                    ram.category,
                    ram.manufacturer,
                    ram.model,
                    ram.price,
                    ram.stock,
                    ram.memory_type,
                    ram.capacity_gb,
                    ram.speed_mts,
                    ram.modules
                )
            )
            row = cursor.fetchone()

    return row_to_ram(row)


@router.get("/{ram_id}", response_model=RAM)
def get_ram_by_id(ram_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, memory_type,
                       capacity_gb, speed_mts, modules
                FROM ram
                WHERE id = %s
                """,
                (ram_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="RAM not found"
        )
    
    return row_to_ram(row)


@router.put(
    "/{ram_id}",
    response_model=RAM,
    dependencies=[Depends(require_admin)],
)
def replace_ram(ram_id: int, ram: RAMReplace):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE ram
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    memory_type = %s,
                    capacity_gb = %s,
                    speed_mts = %s,
                    modules = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, memory_type,
                          capacity_gb, speed_mts, modules
                """,
                (
                    ram.category,
                    ram.manufacturer,
                    ram.model,
                    ram.price,
                    ram.stock,
                    ram.memory_type,
                    ram.capacity_gb,
                    ram.speed_mts,
                    ram.modules,
                    ram_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="RAM not found"
                )

    return row_to_ram(row)


@router.patch(
    "/{ram_id}",
    response_model=RAM,
    dependencies=[Depends(require_admin)],
)
def patch_ram(ram_id: int, ram: RAMUpdate):
    update_data = ram.model_dump(exclude_unset=True)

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

    values.append(ram_id)

    query = f"""
        UPDATE ram
        SET {", ".join(set_parts)}
        WHERE id = %s
        RETURNING id, category, manufacturer, model,
                  price, stock, memory_type,
                  capacity_gb, speed_mts, modules
    """

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="RAM not found"
                )

    return row_to_ram(row)


@router.delete(
    "/{ram_id}",
    response_model=RAM,
    dependencies=[Depends(require_admin)],
)
def delete_ram(ram_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM ram
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, memory_type,
                          capacity_gb, speed_mts, modules
                """,
                (ram_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="RAM not found"
                )

    return row_to_ram(row)


@router.get("/search/combined", response_model=RAMSearchResponse)
def search_ram(
    manufacturer: str | None = None,
    model: str | None = None,
    memory_type: str | None = Query(default=None, min_length=1, max_length=20),
    min_capacity_gb: int | None = Query(default=None, ge=1),
    min_speed_mts: int | None = Query(default=None, ge=1),
    modules: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id", "price", "stock", "manufacturer", "model",
        "capacity_gb", "speed_mts", "modules"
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

    if memory_type is not None:
        conditions.append("LOWER(memory_type) = LOWER(%s)")
        values.append(memory_type.strip())

    if min_capacity_gb is not None:
        conditions.append("capacity_gb >= %s")
        values.append(min_capacity_gb)

    if min_speed_mts is not None:
        conditions.append("speed_mts >= %s")
        values.append(min_speed_mts)

    if modules is not None:
        conditions.append("modules = %s")
        values.append(modules)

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

    count_query = "SELECT COUNT(*) FROM ram" + where_clause

    query = """
        SELECT id, category, manufacturer, model,
               price, stock, memory_type,
               capacity_gb, speed_mts, modules
        FROM ram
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

    results = [row_to_ram(row) for row in rows]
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