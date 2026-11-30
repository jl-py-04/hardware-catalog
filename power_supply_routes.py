"""Power supply catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from power_supply_models import (
    PowerSupply,
    PowerSupplyCreate,
    PowerSupplyReplace,
    PowerSupplyUpdate,
    PowerSupplySearchResponse
)
from utils import row_to_power_supply


router = APIRouter(prefix="/power-supplies", tags=["Power Supplies"])


@router.get("", response_model=list[PowerSupply])
def get_power_supplies():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, wattage, form_factor,
                       efficiency_rating, modularity
                FROM power_supplies
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_power_supply(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=PowerSupply,
    dependencies=[Depends(require_admin)],
)
def add_power_supply(power_supply: PowerSupplyCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO power_supplies (
                    category, manufacturer, model, price, stock,
                    wattage, form_factor, efficiency_rating, modularity
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, wattage, form_factor,
                          efficiency_rating, modularity
                """,
                (
                    power_supply.category,
                    power_supply.manufacturer,
                    power_supply.model,
                    power_supply.price,
                    power_supply.stock,
                    power_supply.wattage,
                    power_supply.form_factor,
                    power_supply.efficiency_rating,
                    power_supply.modularity
                )
            )
            row = cursor.fetchone()

    return row_to_power_supply(row)


@router.get("/{power_supply_id}", response_model=PowerSupply)
def get_power_supply_by_id(power_supply_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, wattage, form_factor,
                       efficiency_rating, modularity
                FROM power_supplies
                WHERE id = %s
                """,
                (power_supply_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Power supply not found"
        )

    return row_to_power_supply(row)


@router.put(
    "/{power_supply_id}",
    response_model=PowerSupply,
    dependencies=[Depends(require_admin)],
)
def replace_power_supply(
    power_supply_id: int,
    power_supply: PowerSupplyReplace
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE power_supplies
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    wattage = %s,
                    form_factor = %s,
                    efficiency_rating = %s,
                    modularity = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, wattage, form_factor,
                          efficiency_rating, modularity
                """,
                (
                    power_supply.category,
                    power_supply.manufacturer,
                    power_supply.model,
                    power_supply.price,
                    power_supply.stock,
                    power_supply.wattage,
                    power_supply.form_factor,
                    power_supply.efficiency_rating,
                    power_supply.modularity,
                    power_supply_id
                )
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Power supply not found"
                )

    return row_to_power_supply(row)


@router.patch(
    "/{power_supply_id}",
    response_model=PowerSupply,
    dependencies=[Depends(require_admin)],
)
def patch_power_supply(
    power_supply_id: int,
    power_supply: PowerSupplyUpdate
):
    update_data = power_supply.model_dump(exclude_unset=True)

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

    values.append(power_supply_id)

    query = f"""
        UPDATE power_supplies
        SET {", ".join(set_parts)}
        WHERE id = %s
        RETURNING id, category, manufacturer, model,
                  price, stock, wattage, form_factor,
                  efficiency_rating, modularity
    """

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Power supply not found"
                )

    return row_to_power_supply(row)


@router.delete(
    "/{power_supply_id}",
    response_model=PowerSupply,
    dependencies=[Depends(require_admin)],
)
def delete_power_supply(power_supply_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM power_supplies
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, wattage, form_factor,
                          efficiency_rating, modularity
                """,
                (power_supply_id,)
            )
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=404,
                    detail="Power supply not found"
                )

    return row_to_power_supply(row)


@router.get("/search/combined", response_model=PowerSupplySearchResponse)
def search_power_supplies(
    manufacturer: str | None = None,
    model: str | None = None,
    form_factor: str | None = Query(default=None, min_length=1, max_length=30),
    efficiency_rating: str | None = Query(
        default=None, min_length=1, max_length=50
    ),
    modularity: str | None = Query(default=None, min_length=1, max_length=20),
    min_wattage: int | None = Query(default=None, ge=1),
    max_wattage: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id", "price", "stock", "manufacturer", "model", "wattage"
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

    if min_wattage is not None and max_wattage is not None:
        if min_wattage > max_wattage:
            raise HTTPException(
                status_code=400,
                detail="min_wattage cannot be greater than max_wattage"
            )

    if modularity is not None:
        modularity = modularity.strip()
        allowed_values = (
            "non-modular",
            "semi-modular",
            "fully modular"
        )
        if modularity.lower() not in allowed_values:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Modularity must be non-modular, "
                    "semi-modular or fully modular"
                )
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
        "form_factor": form_factor,
        "efficiency_rating": efficiency_rating,
        "modularity": modularity
    }

    for column, value in exact_filters.items():
        if value is not None:
            conditions.append(f"LOWER({column}) = LOWER(%s)")
            values.append(value.strip())

    if min_wattage is not None:
        conditions.append("wattage >= %s")
        values.append(min_wattage)

    if max_wattage is not None:
        conditions.append("wattage <= %s")
        values.append(max_wattage)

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

    count_query = "SELECT COUNT(*) FROM power_supplies" + where_clause

    query = """
        SELECT id, category, manufacturer, model,
               price, stock, wattage, form_factor,
               efficiency_rating, modularity
        FROM power_supplies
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

    results = [row_to_power_supply(row) for row in rows]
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