"""CPU cooler catalogue data models, search filters, and pagination state."""

import math

import httpx
import reflex as rx
from pydantic import BaseModel, ValidationError


class CPUCoolerData(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    cooler_type: str
    supported_sockets: list[str]
    height_mm: int | None = None
    radiator_size_mm: int | None = None


class CPUCoolerSearchData(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[CPUCoolerData]


CPU_COOLER_SORT_OPTIONS = {
    "Price: low to high": ("price", "asc"),
    "Price: high to low": ("price", "desc"),
    "Stock: low to high": ("stock", "asc"),
    "Stock: high to low": ("stock", "desc"),
    "Manufacturer: A to Z": ("manufacturer", "asc"),
    "Manufacturer: Z to A": ("manufacturer", "desc"),
    "Model: A to Z": ("model", "asc"),
    "Model: Z to A": ("model", "desc"),
    "Cooler height: low to high": ("height_mm", "asc"),
    "Cooler height: high to low": ("height_mm", "desc"),
    "Radiator size: low to high": ("radiator_size_mm", "asc"),
    "Radiator size: high to low": ("radiator_size_mm", "desc"),
}


class CPUCoolerState(rx.State):
    cpu_coolers: list[CPUCoolerData] = []
    total: int = 0
    page: int = 0
    total_pages: int = 0
    next_offset: int | None = None
    previous_offset: int | None = None
    page_size: str = "20"

    manufacturer_search: str = ""
    model_search: str = ""
    cooler_type_search: str = ""
    socket_search: str = ""
    max_height_mm_search: str = ""
    radiator_size_mm_search: str = ""
    min_price_search: str = ""
    max_price_search: str = ""
    in_stock_only: bool = False
    sort_choice: str = "Default"
    is_loading: bool = False
    error_message: str = ""

    _search_params: dict[str, str | int | float | bool] = {}

    @rx.event
    def set_manufacturer_search(self, value: str):
        self.manufacturer_search = value

    @rx.event
    def set_model_search(self, value: str):
        self.model_search = value

    @rx.event
    def set_cooler_type_search(self, value: str):
        self.cooler_type_search = value

    @rx.event
    def set_socket_search(self, value: str):
        self.socket_search = value

    @rx.event
    def set_max_height_mm_search(self, value: str):
        self.max_height_mm_search = value

    @rx.event
    def set_radiator_size_mm_search(self, value: str):
        self.radiator_size_mm_search = value

    @rx.event
    def set_min_price_search(self, value: str):
        self.min_price_search = value

    @rx.event
    def set_max_price_search(self, value: str):
        self.max_price_search = value

    @rx.event
    def set_in_stock_only(self, value: bool):
        self.in_stock_only = value

    @rx.event
    def set_sort_choice(self, value: str):
        self.sort_choice = value

    @rx.event
    def set_page_size(self, value: str):
        self.page_size = value

    @rx.event
    def reset_filters(self):
        if self.is_loading:
            return

        self.manufacturer_search = ""
        self.model_search = ""
        self.cooler_type_search = ""
        self.socket_search = ""
        self.max_height_mm_search = ""
        self.radiator_size_mm_search = ""
        self.min_price_search = ""
        self.max_price_search = ""
        self.in_stock_only = False
        self.sort_choice = "Default"
        self.page_size = "20"

        return CPUCoolerState.load_cpu_coolers

    @rx.event
    async def load_cpu_coolers(self):
        if self.is_loading:
            return

        self.error_message = ""
        self.cpu_coolers = []
        self.total = 0
        self.page = 0
        self.total_pages = 0
        self.next_offset = None
        self.previous_offset = None
        self._search_params = {}

        if self.page_size not in ("5", "10", "20"):
            self.error_message = "Please choose a valid page size."
            return

        params: dict[str, str | int | float | bool] = {
            "limit": int(self.page_size),
            "offset": 0,
            "in_stock_only": self.in_stock_only,
        }

        if self.sort_choice != "Default":
            selected_sort = CPU_COOLER_SORT_OPTIONS.get(self.sort_choice)

            if selected_sort is None:
                self.error_message = (
                    "Please choose a valid sorting option."
                )
                return

            sort_by, sort_order = selected_sort
            params["sort_by"] = sort_by
            params["sort_order"] = sort_order

        manufacturer = self.manufacturer_search.strip()
        model = self.model_search.strip()

        if manufacturer:
            params["manufacturer"] = manufacturer

        if model:
            params["model"] = model

        cooler_type = self.cooler_type_search.strip()

        if cooler_type:
            if cooler_type.lower() not in ("air", "aio"):
                self.error_message = "Cooler type must be Air or AIO."
                return

            params["cooler_type"] = cooler_type

        socket = self.socket_search.strip()

        if socket:
            if len(socket) > 30:
                self.error_message = (
                    "Socket must contain no more than 30 characters."
                )
                return

            params["socket"] = socket

        integer_inputs = [
            (
                "max_height_mm",
                self.max_height_mm_search.strip(),
                "Maximum cooler height",
            ),
            (
                "radiator_size_mm",
                self.radiator_size_mm_search.strip(),
                "Radiator size",
            ),
        ]

        for parameter, text, label in integer_inputs:
            if not text:
                continue

            try:
                number = int(text)
            except ValueError:
                self.error_message = (
                    f"{label} must be a whole number."
                )
                return

            if not 1 <= number <= 2147483647:
                self.error_message = (
                    f"{label} must be between 1 and 2147483647."
                )
                return

            params[parameter] = number

        price_inputs = {
            "min_price": self.min_price_search.strip(),
            "max_price": self.max_price_search.strip(),
        }

        for parameter, text in price_inputs.items():
            if not text:
                continue

            try:
                price = float(text)
            except ValueError:
                self.error_message = (
                    "Prices must be numbers. Use a dot for decimals."
                )
                return

            if not math.isfinite(price) or price < 0:
                self.error_message = (
                    "Prices must be finite numbers greater than or equal to 0."
                )
                return

            params[parameter] = price

        if "min_price" in params and "max_price" in params:
            if params["min_price"] > params["max_price"]:
                self.error_message = (
                    "Minimum price cannot be greater than maximum price."
                )
                return

        self.is_loading = True
        yield

        await self._fetch_cpu_cooler_page(params)

    @rx.event
    async def next_page(self):
        if self.is_loading or self.next_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.next_offset

        self.is_loading = True
        yield

        await self._fetch_cpu_cooler_page(params)

    @rx.event
    async def previous_page(self):
        if self.is_loading or self.previous_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.previous_offset

        self.is_loading = True
        yield

        await self._fetch_cpu_cooler_page(params)

    async def _fetch_cpu_cooler_page(
        self,
        params: dict[str, str | int | float | bool],
    ):
        self.error_message = ""
        self.cpu_coolers = []
        self.total = 0
        self.page = 0
        self.total_pages = 0
        self.next_offset = None
        self.previous_offset = None

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://127.0.0.1:8000/cpu-coolers/search/combined",
                    params=params,
                )
                response.raise_for_status()

            search_data = CPUCoolerSearchData.model_validate(
                response.json()
            )

            self.cpu_coolers = search_data.results
            self.total = search_data.total
            self.page = (
                search_data.page if search_data.total > 0 else 0
            )
            self.total_pages = search_data.total_pages
            self.next_offset = search_data.next_offset
            self.previous_offset = search_data.previous_offset
            self._search_params = params.copy()

        except httpx.HTTPStatusError:
            self.error_message = (
                "The CPU cooler catalog is currently unavailable. "
                "Please try again."
            )

        except httpx.RequestError:
            self.error_message = (
                "Could not connect to the catalog. Please try again."
            )

        except (ValidationError, ValueError):
            self.error_message = (
                "The catalog returned unexpected data. Please try again."
            )

        finally:
            self.is_loading = False