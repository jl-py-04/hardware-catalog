"""CPU cooler catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from cpu_cooler_models import (
    CPUCooler,
    CPUCoolerCreate,
    CPUCoolerReplace,
    CPUCoolerUpdate,
    CPUCoolerSearchResponse,
)
from utils import row_to_cpu_cooler


router = APIRouter(prefix="/cpu-coolers", tags=["CPU Coolers"])


@router.get("", response_model=list[CPUCooler])
def get_cpu_coolers():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, cooler_type, supported_sockets,
                       height_mm, radiator_size_mm
                FROM cpu_coolers
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_cpu_cooler(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=CPUCooler,
    dependencies=[Depends(require_admin)],
)
def add_cpu_cooler(cpu_cooler: CPUCoolerCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO cpu_coolers (
                    category, manufacturer, model, price, stock,
                    cooler_type, supported_sockets,
                    height_mm, radiator_size_mm
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, cooler_type, supported_sockets,
                          height_mm, radiator_size_mm
                """,
                (
                    cpu_cooler.category,
                    cpu_cooler.manufacturer,
                    cpu_cooler.model,
                    cpu_cooler.price,
                    cpu_cooler.stock,
                    cpu_cooler.cooler_type,
                    cpu_cooler.supported_sockets,
                    cpu_cooler.height_mm,
                    cpu_cooler.radiator_size_mm
                )
            )
            row = cursor.fetchone()

    return row_to_cpu_cooler(row)


@router.get("/{cpu_cooler_id}", response_model=CPUCooler)
def get_cpu_cooler(cpu_cooler_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, cooler_type, supported_sockets,
                       height_mm, radiator_size_mm
                FROM cpu_coolers
                WHERE id = %s
                """,
                (cpu_cooler_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="CPU cooler not found"
        )

    return row_to_cpu_cooler(row)


@router.put(
    "/{cpu_cooler_id}",
    response_model=CPUCooler,
    dependencies=[Depends(require_admin)],
)
def replace_cpu_cooler(
    cpu_cooler_id: int,
    cpu_cooler: CPUCoolerReplace,
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE cpu_coolers
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    cooler_type = %s,
                    supported_sockets = %s,
                    height_mm = %s,
                    radiator_size_mm = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, cooler_type, supported_sockets,
                          height_mm, radiator_size_mm
                """,
                (
                    cpu_cooler.category,
                    cpu_cooler.manufacturer,
                    cpu_cooler.model,
                    cpu_cooler.price,
                    cpu_cooler.stock,
                    cpu_cooler.cooler_type,
                    cpu_cooler.supported_sockets,
                    cpu_cooler.height_mm,
                    cpu_cooler.radiator_size_mm,
                    cpu_cooler_id
                )
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="CPU cooler not found"
        )

    return row_to_cpu_cooler(row)


@router.patch(
    "/{cpu_cooler_id}",
    response_model=CPUCooler,
    dependencies=[Depends(require_admin)],
)
def update_cpu_cooler(
    cpu_cooler_id: int,
    cpu_cooler: CPUCoolerUpdate,
):
    updates = cpu_cooler.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, cooler_type, supported_sockets,
                       height_mm, radiator_size_mm
                FROM cpu_coolers
                WHERE id = %s
                FOR UPDATE
                """,
                (cpu_cooler_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="CPU cooler not found"
                )

            merged = row_to_cpu_cooler(row)
            merged.update(updates)

            cooler_type = merged["cooler_type"].strip().lower()

            if cooler_type == "air" and merged["radiator_size_mm"] is not None:
                raise HTTPException(
                    status_code=422,
                    detail="Air coolers cannot have a radiator size"
                )

            if cooler_type == "aio" and merged["height_mm"] is not None:
                raise HTTPException(
                    status_code=422,
                    detail="AIO coolers cannot have an air cooler height"
                )

            assignments = ", ".join(
                f"{field} = %s" for field in updates
            )
            values = list(updates.values())
            values.append(cpu_cooler_id)

            cursor.execute(
                f"""
                UPDATE cpu_coolers
                SET {assignments}
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, cooler_type, supported_sockets,
                          height_mm, radiator_size_mm
                """,
                values
            )
            updated_row = cursor.fetchone()

    return row_to_cpu_cooler(updated_row)


@router.delete(
    "/{cpu_cooler_id}",
    response_model=CPUCooler,
    dependencies=[Depends(require_admin)],
)
def delete_cpu_cooler(cpu_cooler_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM cpu_coolers
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, cooler_type, supported_sockets,
                          height_mm, radiator_size_mm
                """,
                (cpu_cooler_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="CPU cooler not found"
        )

    return row_to_cpu_cooler(row)


@router.get("/search/combined", response_model=CPUCoolerSearchResponse)
def search_cpu_coolers(
    manufacturer: str | None = None,
    model: str | None = None,
    cooler_type: str | None = None,
    socket: str | None = None,
    max_height_mm: int | None = Query(default=None, ge=1),
    radiator_size_mm: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id",
        "price",
        "stock",
        "manufacturer",
        "model",
        "height_mm",
        "radiator_size_mm",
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

    conditions = []
    params = []

    if manufacturer is not None:
        conditions.append("manufacturer ILIKE %s")
        params.append(f"%{manufacturer.strip()}%")

    if model is not None:
        conditions.append("model ILIKE %s")
        params.append(f"%{model.strip()}%")

    if cooler_type is not None:
        normalized_type = cooler_type.strip().lower()

        if normalized_type not in ("air", "aio"):
            raise HTTPException(
                status_code=422,
                detail="Cooler type must be Air or AIO"
            )

        conditions.append("LOWER(cooler_type) = %s")
        params.append(normalized_type)

    if socket is not None:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM unnest(supported_sockets) AS supported(socket_name)
                WHERE LOWER(supported.socket_name) = LOWER(%s)
            )
            """
        )
        params.append(socket.strip())

    if max_height_mm is not None:
        conditions.append("height_mm <= %s")
        params.append(max_height_mm)

    if radiator_size_mm is not None:
        conditions.append("radiator_size_mm = %s")
        params.append(radiator_size_mm)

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
        "height_mm": "height_mm",
        "radiator_size_mm": "radiator_size_mm",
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
                f"SELECT COUNT(*) FROM cpu_coolers{where_clause}",
                params
            )
            total = cursor.fetchone()[0]

            cursor.execute(
                f"""
                SELECT id, category, manufacturer, model,
                       price, stock, cooler_type, supported_sockets,
                       height_mm, radiator_size_mm
                FROM cpu_coolers
                {where_clause}
                ORDER BY {order_clause}
                LIMIT %s OFFSET %s
                """,
                params + [limit, offset]
            )
            rows = cursor.fetchall()

    results = [row_to_cpu_cooler(row) for row in rows]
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