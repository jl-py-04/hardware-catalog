"""GPU catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from gpu_models import GPU, GPUCreate, GPUReplace, GPUUpdate, GPUSearchResponse
from utils import row_to_gpu


router = APIRouter(prefix="/gpus", tags=["GPUs"])


@router.get("", response_model=list[GPU])
def get_gpus():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, vram_gb, power_watts
                FROM gpus
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_gpu(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=GPU,
    dependencies=[Depends(require_admin)],
)
def add_gpu(gpu: GPUCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO gpus (
                    category, manufacturer, model, price,
                    stock, vram_gb, power_watts
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, vram_gb, power_watts
                """,
                (
                    gpu.category,
                    gpu.manufacturer,
                    gpu.model,
                    gpu.price,
                    gpu.stock,
                    gpu.vram_gb,
                    gpu.power_watts
                )
            )
            row = cursor.fetchone()

    return row_to_gpu(row)


@router.get("/{gpu_id}", response_model=GPU)
def get_gpu(gpu_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, vram_gb, power_watts
                FROM gpus
                WHERE id = %s
                """,
                (gpu_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="GPU not found")

    return row_to_gpu(row)


@router.put(
    "/{gpu_id}",
    response_model=GPU,
    dependencies=[Depends(require_admin)],
)
def replace_gpu(gpu_id: int, gpu: GPUReplace):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE gpus
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    vram_gb = %s,
                    power_watts = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, vram_gb, power_watts
                """,
                (
                    gpu.category,
                    gpu.manufacturer,
                    gpu.model,
                    gpu.price,
                    gpu.stock,
                    gpu.vram_gb,
                    gpu.power_watts,
                    gpu_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="GPU not found"
                )

    return row_to_gpu(row)


@router.patch(
    "/{gpu_id}",
    response_model=GPU,
    dependencies=[Depends(require_admin)],
)
def patch_gpu(gpu_id: int, gpu: GPUUpdate):
    update_data = gpu.model_dump(exclude_unset=True)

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

    values.append(gpu_id)

    query = f"""
        UPDATE gpus
        SET {", ".join(set_parts)}
        WHERE id = %s
        RETURNING id, category, manufacturer, model,
                  price, stock, vram_gb, power_watts
    """

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="GPU not found"
                )

    return row_to_gpu(row)


@router.delete(
    "/{gpu_id}",
    response_model=GPU,
    dependencies=[Depends(require_admin)],
)
def delete_gpu(gpu_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM gpus
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, vram_gb, power_watts
                """,
                (gpu_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="GPU not found"
                )

    return row_to_gpu(row)


@router.get("/search/combined", response_model=GPUSearchResponse)
def search_gpus(
    manufacturer: str | None = None,
    model: str | None = None,
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    min_vram_gb: int | None = Query(default=None, ge=1),
    max_power_watts: int | None = Query(default=None, ge=1),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id", "price", "stock", "manufacturer",
        "model", "vram_gb", "power_watts"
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

    if min_price is not None:
        conditions.append("price >= %s")
        values.append(min_price)

    if max_price is not None:
        conditions.append("price <= %s")
        values.append(max_price)

    if min_vram_gb is not None:
        conditions.append("vram_gb >= %s")
        values.append(min_vram_gb)

    if max_power_watts is not None:
        conditions.append("power_watts <= %s")
        values.append(max_power_watts)

    if in_stock_only:
        conditions.append("stock > 0")

    where_clause = ""
    if conditions:
        where_clause = " WHERE " + " AND ".join(conditions)

    count_query = "SELECT COUNT(*) FROM gpus" + where_clause

    query = """
        SELECT id, category, manufacturer, model,
               price, stock, vram_gb, power_watts
        FROM gpus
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

    results = [row_to_gpu(row) for row in rows]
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