"""Case catalogue endpoints for browsing and administration."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from auth_dependencies import require_admin
from database import get_db_connection
from case_models import (
    Case,
    CaseCreate,
    CaseReplace,
    CaseUpdate,
    CaseSearchResponse,
)
from utils import row_to_case


router = APIRouter(prefix="/cases", tags=["Cases"])


@router.get("", response_model=list[Case])
def get_cases():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, case_type,
                       motherboard_form_factors, psu_form_factors,
                       max_gpu_length_mm, max_cpu_cooler_height_mm
                FROM cases
                ORDER BY id
                """
            )
            rows = cursor.fetchall()

    return [row_to_case(row) for row in rows]


@router.post(
    "",
    status_code=201,
    response_model=Case,
    dependencies=[Depends(require_admin)],
)
def add_case(case: CaseCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO cases (
                    category, manufacturer, model, price, stock,
                    case_type, motherboard_form_factors,
                    psu_form_factors, max_gpu_length_mm,
                    max_cpu_cooler_height_mm
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, category, manufacturer, model,
                          price, stock, case_type,
                          motherboard_form_factors, psu_form_factors,
                          max_gpu_length_mm, max_cpu_cooler_height_mm
                """,
                (
                    case.category,
                    case.manufacturer,
                    case.model,
                    case.price,
                    case.stock,
                    case.case_type,
                    case.motherboard_form_factors,
                    case.psu_form_factors,
                    case.max_gpu_length_mm,
                    case.max_cpu_cooler_height_mm
                )
            )
            row = cursor.fetchone()

    return row_to_case(row)


@router.get("/{case_id}", response_model=Case)
def get_case(case_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, category, manufacturer, model,
                       price, stock, case_type,
                       motherboard_form_factors, psu_form_factors,
                       max_gpu_length_mm, max_cpu_cooler_height_mm
                FROM cases
                WHERE id = %s
                """,
                (case_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Case not found")

    return row_to_case(row)


@router.put(
    "/{case_id}",
    response_model=Case,
    dependencies=[Depends(require_admin)],
)
def replace_case(case_id: int, case: CaseReplace):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE cases
                SET category = %s,
                    manufacturer = %s,
                    model = %s,
                    price = %s,
                    stock = %s,
                    case_type = %s,
                    motherboard_form_factors = %s,
                    psu_form_factors = %s,
                    max_gpu_length_mm = %s,
                    max_cpu_cooler_height_mm = %s
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, case_type,
                          motherboard_form_factors, psu_form_factors,
                          max_gpu_length_mm, max_cpu_cooler_height_mm
                """,
                (
                    case.category,
                    case.manufacturer,
                    case.model,
                    case.price,
                    case.stock,
                    case.case_type,
                    case.motherboard_form_factors,
                    case.psu_form_factors,
                    case.max_gpu_length_mm,
                    case.max_cpu_cooler_height_mm,
                    case_id
                )
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Case not found")

    return row_to_case(row)


@router.patch(
    "/{case_id}",
    response_model=Case,
    dependencies=[Depends(require_admin)],
)
def update_case(case_id: int, case: CaseUpdate):
    updates = case.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    assignments = ", ".join(
        f"{field} = %s" for field in updates
    )
    values = list(updates.values())
    values.append(case_id)

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE cases
                SET {assignments}
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, case_type,
                          motherboard_form_factors, psu_form_factors,
                          max_gpu_length_mm, max_cpu_cooler_height_mm
                """,
                values
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Case not found")

    return row_to_case(row)


@router.delete(
    "/{case_id}",
    response_model=Case,
    dependencies=[Depends(require_admin)],
)
def delete_case(case_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM cases
                WHERE id = %s
                RETURNING id, category, manufacturer, model,
                          price, stock, case_type,
                          motherboard_form_factors, psu_form_factors,
                          max_gpu_length_mm, max_cpu_cooler_height_mm
                """,
                (case_id,)
            )
            row = cursor.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Case not found")

    return row_to_case(row)


@router.get("/search/combined", response_model=CaseSearchResponse)
def search_cases(
    manufacturer: str | None = None,
    model: str | None = None,
    case_type: str | None = None,
    motherboard_form_factor: str | None = None,
    psu_form_factor: str | None = None,
    min_gpu_length_mm: int | None = Query(default=None, ge=1),
    min_cpu_cooler_height_mm: int | None = Query(default=None, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock_only: bool = False,
    sort_by: Literal[
        "id",
        "price",
        "stock",
        "manufacturer",
        "model",
        "max_gpu_length_mm",
        "max_cpu_cooler_height_mm",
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

    if case_type is not None:
        conditions.append("LOWER(case_type) = LOWER(%s)")
        params.append(case_type.strip())

    if motherboard_form_factor is not None:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM unnest(motherboard_form_factors) AS supported(form_factor)
                WHERE LOWER(supported.form_factor) = LOWER(%s)
            )
            """
        )
        params.append(motherboard_form_factor.strip())

    if psu_form_factor is not None:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM unnest(psu_form_factors) AS supported(form_factor)
                WHERE LOWER(supported.form_factor) = LOWER(%s)
            )
            """
        )
        params.append(psu_form_factor.strip())

    if min_gpu_length_mm is not None:
        conditions.append("max_gpu_length_mm >= %s")
        params.append(min_gpu_length_mm)

    if min_cpu_cooler_height_mm is not None:
        conditions.append("max_cpu_cooler_height_mm >= %s")
        params.append(min_cpu_cooler_height_mm)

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
        "max_gpu_length_mm": "max_gpu_length_mm",
        "max_cpu_cooler_height_mm": "max_cpu_cooler_height_mm",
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
                f"SELECT COUNT(*) FROM cases{where_clause}",
                params
            )
            total = cursor.fetchone()[0]

            cursor.execute(
                f"""
                SELECT id, category, manufacturer, model,
                       price, stock, case_type,
                       motherboard_form_factors, psu_form_factors,
                       max_gpu_length_mm, max_cpu_cooler_height_mm
                FROM cases
                {where_clause}
                ORDER BY {order_clause}
                LIMIT %s OFFSET %s
                """,
                params + [limit, offset]
            )
            rows = cursor.fetchall()

    results = [row_to_case(row) for row in rows]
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