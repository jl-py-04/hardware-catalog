"""CPU catalogue endpoints for browsing and administration."""

from contextlib import closing
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from cpu_models import (
    CPU,
    CPUCreate,
    CPUReplace,
    CPUUpdate,
    CPUSearchResponse,
)
from utils import row_to_cpu

router = APIRouter(tags=["CPUs"])


@router.get("/cpus", response_model=list[CPU], summary="Get CPUs")
def get_cpus():
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model, price, stock, socket, cores, threads
                FROM cpus
                ORDER BY id
                """
            )
            hardware_list = []
            rows = cursor.fetchall()

            for row in rows:
                hardware_list.append(row_to_cpu(row))

    return hardware_list


@router.post(
    "/cpus",
    status_code=201,
    response_model=CPU,
    dependencies=[Depends(require_admin)],
)
def add_cpu(cpu: CPUCreate):
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                """
                INSERT INTO cpus (
                    category, manufacturer, model, price, stock,
                    socket, cores, threads
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model, price, stock,
                          socket, cores, threads
                """,
                (
                    cpu.category,
                    cpu.manufacturer,
                    cpu.model,
                    cpu.price,
                    cpu.stock,
                    cpu.socket,
                    cpu.cores,
                    cpu.threads,
                ),
            )
            row = cursor.fetchone()
            connection.commit()
            new_cpu = row_to_cpu(row)

    return new_cpu


@router.get("/cpus/{cpu_id}", response_model=CPU)
def get_cpu(cpu_id: int):
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model, price, stock, socket, cores, threads
                FROM cpus
                WHERE id = %s
                """,
                (cpu_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="CPU not found")
            cpu = row_to_cpu(row)

    return cpu


@router.put(
    "/cpus/{cpu_id}",
    response_model=CPU,
    dependencies=[Depends(require_admin)],
)
def replace_cpu(cpu_id: int, cpu: CPUReplace):
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                """
                UPDATE cpus
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    socket = %s,
                    cores = %s,
                    threads = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model, price, stock,
                          socket, cores, threads
                """,
                (
                    cpu.category,
                    cpu.manufacturer,
                    cpu.model,
                    cpu.price,
                    cpu.stock,
                    cpu.socket,
                    cpu.cores,
                    cpu.threads,
                    cpu_id,
                ),
            )
            row = cursor.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="CPU not found")
            connection.commit()
            updated_cpu = row_to_cpu(row)

    return updated_cpu


@router.delete(
    "/cpus/{cpu_id}",
    response_model=CPU,
    dependencies=[Depends(require_admin)],
)
def delete_cpu(cpu_id: int):
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                """
                DELETE FROM cpus
                WHERE id = %s
                RETURNING id, category, manufacturer, model, price, stock, socket, cores, threads
                """,
                (cpu_id,),
            )
            row = cursor.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="CPU not found")
            connection.commit()
            deleted_cpu = row_to_cpu(row)

    return deleted_cpu


@router.patch(
    "/cpus/{cpu_id}",
    response_model=CPU,
    dependencies=[Depends(require_admin)],
)
def patch_cpu(cpu_id: int, cpu: CPUUpdate):
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            update_data = cpu.model_dump(exclude_unset=True)
            if not update_data:
                raise HTTPException(status_code=400, detail="No fields to update")
            set_parts = []
            values = []
            for field, value in update_data.items():
                set_parts.append(f"{field} = %s")
                values.append(value)
            values.append(cpu_id)
            query = f"""
                UPDATE cpus
                SET {", ".join(set_parts)}
                WHERE id = %s
                RETURNING id, category, manufacturer, model, price, stock, socket, cores, threads
            """
            cursor.execute(query, values)
            row = cursor.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="CPU not found")
            connection.commit()
            updated_cpu = row_to_cpu(row)

    return updated_cpu


@router.get("/cpus/search/combined", response_model=CPUSearchResponse)
def search_combined(
    category: str | None = None,
    manufacturer: str | None = None,
    model: str | None = None,
    socket: str | None = Query(default=None, min_length=1, max_length=30),
    min_cores: int | None = Query(default=None, ge=1),
    max_price: float | None = Query(default=None, ge=0),
    min_price: float | None = 
    Query(default=None, ge=0),
    min_stock: int | None =
    Query(default=None, ge=0),
    in_stock_only: bool = False,
    out_of_stock_only: bool = False,
    sort_by: Literal["price", "stock", "manufacturer", "model"] | None = None,
    sort_order: Literal["asc", "desc"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    
    if in_stock_only and out_of_stock_only:
        raise HTTPException(
        status_code=400,
        detail="in_stock_only and out_of_stock_only cannot both be true"
    )
    
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
        status_code=400,
        detail="min_price cannot be greater than max_price"
    )

    query = """
    SELECT id, category, manufacturer, model, price, stock, socket, cores, threads
    FROM cpus
    WHERE 1 = 1
    """
    count_query = """
    SELECT COUNT(*)
    FROM cpus
    WHERE 1 = 1
    """
    
    values = []
    count_values = []
    if socket is not None:
        query += " AND LOWER(socket) = LOWER(%s)"
        count_query += " AND LOWER(socket) = LOWER(%s)"
        values.append(socket.strip())
        count_values.append(socket.strip())

    if min_cores is not None:
        query += " AND cores >= %s"
        count_query += " AND cores >= %s"
        values.append(min_cores)
        count_values.append(min_cores)
    if manufacturer is not None:
        query += " AND manufacturer ILIKE %s"
        count_query += " AND manufacturer ILIKE %s"
    
        manufacturer_value = f"%{manufacturer}%"
        values.append(manufacturer_value)
        count_values.append(manufacturer_value)
    
    if max_price is not None:
        query += " AND price <= %s"
        count_query += " AND price <= %s"
    
        values.append(max_price)
        count_values.append(max_price)
    
    if min_price is not None:
        query += " AND price >= %s"
        count_query += " AND price >= %s"
    
        values.append(min_price)
        count_values.append(min_price)
    
    if min_stock is not None:
        query += " AND stock >= %s"
        count_query += " AND stock >= %s"
        values.append(min_stock)
        count_values.append(min_stock)
    
    if in_stock_only:
        query += " AND stock > 0"
        count_query += " AND stock > 0" 
    
    if out_of_stock_only:
        query += " AND (stock = 0 OR stock IS NULL)"
        count_query += " AND (stock = 0 OR stock IS NULL)"
    
    if model is not None:
        query += " AND model ILIKE %s"
        count_query += " AND model ILIKE %s"
        model_value = f"%{model}%"
        values.append(model_value)
        count_values.append(model_value)
    
    if category is not None:
        query += " AND category ILIKE %s"
        count_query += " AND category ILIKE %s"
    
        category_value = f"%{category}%"
        values.append(category_value)
        count_values.append(category_value)
    
    if (sort_by is None) != (sort_order is None):
         raise HTTPException(
         status_code=400,
         detail="sort_by and sort_order must be provided together"
    )

    if sort_by is not None and sort_order is not None:
                    query += f" ORDER BY {sort_by} {sort_order.upper()} NULLS LAST, id ASC"
    else:
        query += " ORDER BY id"
    query += " LIMIT %s OFFSET %s"
    values.extend([limit, offset])
    with closing(get_db_connection()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(count_query, count_values)
            total = cursor.fetchone()[0]
            cursor.execute(query, values)
            rows = cursor.fetchall()
    
    cpus = []
    
    for row in rows:
        cpu = row_to_cpu(row)   
        cpus.append(cpu)
    
    has_more = offset + len(cpus) < total
    next_offset = offset + limit if has_more else None
    previous_offset = max(offset - limit, 0) if offset > 0 else None
    page = (offset // limit) + 1
    total_pages = (total + limit - 1) // limit
    
    return {
    "total": total,
    "limit": limit,
    "offset": offset,
    "page": page,
    "total_pages": total_pages,
    "has_more": has_more,
    "next_offset": next_offset,
    "previous_offset": previous_offset,
    "results": cpus
}
    