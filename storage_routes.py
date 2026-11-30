"""Storage catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from storage_models import (
    Storage,
    StorageCreate,
    StorageReplace,
    StorageUpdate,
    StorageSearchResponse
)
from utils import row_to_storage

router = APIRouter(prefix="/storage", tags=["Storage"])


@router.get("", response_model=list[Storage])
def get_storage():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, storage_type, capacity_gb,
                       interface, form_factor,
                       read_speed_mbps, write_speed_mbps
                FROM storage
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_storage(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=Storage,
    dependencies=[Depends(require_admin)],
)
def add_storage(storage: StorageCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO storage (
                    category, manufacturer, model, price, stock,
                    storage_type, capacity_gb, interface, form_factor,
                    read_speed_mbps, write_speed_mbps
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, storage_type, capacity_gb,
                          interface, form_factor,
                          read_speed_mbps, write_speed_mbps
                """,
                (
                    storage.category,
                    storage.manufacturer,
                    storage.model,
                    storage.price,
                    storage.stock,
                    storage.storage_type,
                    storage.capacity_gb,
                    storage.interface,
                    storage.form_factor,
                    storage.read_speed_mbps,
                    storage.write_speed_mbps
                )
            )
            row = cursor.fetchone()

    return row_to_storage(row)


@router.get("/{storage_id}", response_model=Storage)
def get_storage_by_id(storage_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, storage_type, capacity_gb,
                       interface, form_factor,
                       read_speed_mbps, write_speed_mbps
                FROM storage
                WHERE id = %s
                """,
                (storage_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Storage not found"
        )

    return row_to_storage(row)


@router.put(
    "/{storage_id}",
    response_model=Storage,
    dependencies=[Depends(require_admin)],
)
def replace_storage(storage_id: int, storage: StorageReplace):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE storage
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    storage_type = %s,
                    capacity_gb = %s,
                    interface = %s,
                    form_factor = %s,
                    read_speed_mbps = %s,
                    write_speed_mbps = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, storage_type, capacity_gb,
                          interface, form_factor,
                          read_speed_mbps, write_speed_mbps
                """,
                (
                    storage.category,
                    storage.manufacturer,
                    storage.model,
                    storage.price,
                    storage.stock,
                    storage.storage_type,
                    storage.capacity_gb,
                    storage.interface,
                    storage.form_factor,
                    storage.read_speed_mbps,
                    storage.write_speed_mbps,
                    storage_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Storage not found"
                )

    return row_to_storage(row)


@router.patch(
    "/{storage_id}",
    response_model=Storage,
    dependencies=[Depends(require_admin)],
)
def patch_storage(storage_id: int, storage: StorageUpdate):
    update_data = storage.model_dump(exclude_unset=True)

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

    values.append(storage_id)

    query = f"""
        UPDATE storage
        SET {", ".join(set_parts)}
        WHERE id = %s
        RETURNING id, category, manufacturer, model,
                  price, stock, storage_type, capacity_gb,
                  interface, form_factor,
                  read_speed_mbps, write_speed_mbps
    """

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Storage not found"
                )

    return row_to_storage(row)


@router.delete(
    "/{storage_id}",
    response_model=Storage,
    dependencies=[Depends(require_admin)],
)
def delete_storage(storage_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM storage
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, storage_type, capacity_gb,
                          interface, form_factor,
                          read_speed_mbps, write_speed_mbps
                """,
                (storage_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Storage not found"
                )

    return row_to_storage(row)


@router.get("/search/combined", response_model=StorageSearchResponse)
def search_storage(
    manufacturer: str | None = None,
    model: str | None = None,
    storage_type: str | None = Query(default=None, min_length=1, max_length=10),
    interface: str | None = Query(default=None, min_length=1, max_length=30),
    form_factor: str | None = Query(default=None, min_length=1, max_length=30),
    min_capacity_gb: int | None = Query(default=None, ge=1),
    min_read_speed_mbps: int | None = Query(default=None, ge=1),
    min_write_speed_mbps: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id", "price", "stock", "manufacturer", "model",
        "capacity_gb", "read_speed_mbps", "write_speed_mbps"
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

    if storage_type is not None:
        storage_type = storage_type.strip()
        if storage_type.upper() not in ("SSD", "HDD"):
            raise HTTPException(
                status_code=422,
                detail="Storage type must be SSD or HDD"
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
        "storage_type": storage_type,
        "interface": interface,
        "form_factor": form_factor
    }

    for column, value in exact_filters.items():
        if value is not None:
            conditions.append(f"LOWER({column}) = LOWER(%s)")
            values.append(value.strip())

    minimum_filters = {
        "capacity_gb": min_capacity_gb,
        "read_speed_mbps": min_read_speed_mbps,
        "write_speed_mbps": min_write_speed_mbps
    }

    for column, value in minimum_filters.items():
        if value is not None:
            conditions.append(f"{column} >= %s")
            values.append(value)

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

    count_query = "SELECT COUNT(*) FROM storage" + where_clause

    query = """
        SELECT id, category, manufacturer, model,
               price, stock, storage_type, capacity_gb,
               interface, form_factor,
               read_speed_mbps, write_speed_mbps
        FROM storage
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

    results = [row_to_storage(row) for row in rows]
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