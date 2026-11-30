"""Read a small selection of public catalog data for the assistant."""

from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded
from catalog_chat_models import CatalogSearchRequest, CatalogSearchResult
from database import get_db_connection


_COMMON_COLUMNS = ("id", "category", "manufacturer", "model", "price", "stock")

_CATALOG = {
    "cpus": ("cpus", ("socket", "cores", "threads")),
    "gpus": ("gpus", ("vram_gb", "power_watts")),
    "motherboards": (
        "motherboards",
        ("socket", "chipset", "form_factor", "memory_type", "memory_slots", "max_memory_gb"),
    ),
    "ram": ("ram", ("memory_type", "capacity_gb", "speed_mts", "modules")),
    "storage": (
        "storage",
        ("storage_type", "capacity_gb", "interface", "form_factor", "read_speed_mbps", "write_speed_mbps"),
    ),
    "power-supplies": (
        "power_supplies", ("wattage", "form_factor", "efficiency_rating", "modularity"),
    ),
    "cases": (
        "cases",
        ("case_type", "motherboard_form_factors", "psu_form_factors", "max_gpu_length_mm", "max_cpu_cooler_height_mm"),
    ),
    "cpu-coolers": (
        "cpu_coolers", ("cooler_type", "supported_sockets", "height_mm", "radiator_size_mm"),
    ),
    "case-fans": ("case_fans", ("size_mm", "max_rpm", "pwm")),
}


class CatalogSearchError(RuntimeError):
    """Report a catalog lookup failure without exposing database details."""


def _is_deadline_failure(error: BaseException) -> bool:
    # Cleanup may raise while another exception is active. Its context retains
    # that original failure, even when several cleanup operations also fail.
    seen = set()
    current = error
    for _ in range(8):
        if current is None or id(current) in seen:
            break
        seen.add(id(current))
        if isinstance(current, ChatDeadlineExceeded) or getattr(current, "sqlstate", None) == "57014":
            return True
        current = current.__context__
    return False


def _contains_pattern(value: str) -> str:
    escaped = value.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return f"%{escaped}%"


def search_catalog(
    request: CatalogSearchRequest,
    *,
    deadline: ChatDeadline | None = None,
) -> list[CatalogSearchResult]:
    deadline = deadline if deadline is not None else ChatDeadline.start()
    deadline.check()
    request = CatalogSearchRequest.model_validate(request.model_dump(warnings=False))
    table, specific_columns = _CATALOG[request.resource]
    columns = _COMMON_COLUMNS + specific_columns
    conditions = []
    parameters = []

    for column, value in (
        ("manufacturer", request.manufacturer),
        ("model", request.model),
    ):
        if value is not None:
            conditions.append(f"{column} ILIKE %s ESCAPE '!'")
            parameters.append(_contains_pattern(value))

    if request.min_price is not None:
        conditions.append("price >= %s")
        parameters.append(request.min_price)
    if request.max_price is not None:
        conditions.append("price <= %s")
        parameters.append(request.max_price)
    if request.in_stock_only:
        conditions.append("stock > 0")
    if request.item_ids:
        conditions.append("id = ANY(%s)")
        parameters.append(request.item_ids)

    query = f"SELECT {', '.join(columns)} FROM public.{table}"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY price ASC NULLS LAST, id ASC LIMIT %s"
    parameters.append(request.limit)

    try:
        deadline.check()
        connection = get_db_connection()
        try:
            deadline.check()
            with connection.transaction():
                deadline.check()
                cursor = connection.cursor()
                try:
                    deadline.check()
                    cursor.execute("SET TRANSACTION READ ONLY")
                    deadline.check()
                    timeout_ms = max(1, min(5000, int(deadline.remaining_seconds() * 1000)))
                    cursor.execute(
                        "SELECT set_config('statement_timeout', %s, true)",
                        (str(timeout_ms) + "ms",),
                    )
                    deadline.check()
                    cursor.execute(query, parameters)
                    deadline.check()
                    rows = cursor.fetchall()
                    deadline.check()
                finally:
                    cursor.close()
            deadline.check()
        finally:
            connection.close()
        deadline.check()

        results = []
        for row in rows:
            deadline.check()
            values = dict(zip(columns, row, strict=True))
            common = {column: values.pop(column) for column in _COMMON_COLUMNS}
            results.append(
                CatalogSearchResult(
                    resource=request.resource,
                    **common,
                    specifications=values,
                )
            )
        deadline.check()
        return results
    except ChatDeadlineExceeded:
        raise
    except Exception as error:
        if _is_deadline_failure(error):
            raise ChatDeadlineExceeded("The catalog assistant took too long to respond.") from None
        raise CatalogSearchError("Catalog search is temporarily unavailable.") from None