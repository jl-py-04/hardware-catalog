"""Motherboard catalogue data models, search filters, and pagination state."""

import math

import httpx
import reflex as rx
from pydantic import BaseModel, ValidationError


class MotherboardData(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    socket: str
    chipset: str
    form_factor: str
    memory_type: str
    memory_slots: int
    max_memory_gb: int


class MotherboardSearchData(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[MotherboardData]


MOTHERBOARD_SORT_OPTIONS = {
    "Price: low to high": ("price", "asc"),
    "Price: high to low": ("price", "desc"),
    "Stock: low to high": ("stock", "asc"),
    "Stock: high to low": ("stock", "desc"),
    "Manufacturer: A to Z": ("manufacturer", "asc"),
    "Manufacturer: Z to A": ("manufacturer", "desc"),
    "Model: A to Z": ("model", "asc"),
    "Model: Z to A": ("model", "desc"),
    "Memory slots: low to high": ("memory_slots", "asc"),
    "Memory slots: high to low": ("memory_slots", "desc"),
    "RAM capacity: low to high": ("max_memory_gb", "asc"),
    "RAM capacity: high to low": ("max_memory_gb", "desc"),
}


class MotherboardState(rx.State):
    motherboards: list[MotherboardData] = []
    total: int = 0
    page: int = 0
    total_pages: int = 0
    next_offset: int | None = None
    previous_offset: int | None = None
    page_size: str = "20"

    manufacturer_search: str = ""
    model_search: str = ""
    socket_search: str = ""
    chipset_search: str = ""
    form_factor_search: str = ""
    memory_type_search: str = ""
    min_memory_slots_search: str = ""
    min_max_memory_search: str = ""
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
    def set_socket_search(self, value: str):
        self.socket_search = value

    @rx.event
    def set_chipset_search(self, value: str):
        self.chipset_search = value

    @rx.event
    def set_form_factor_search(self, value: str):
        self.form_factor_search = value

    @rx.event
    def set_memory_type_search(self, value: str):
        self.memory_type_search = value

    @rx.event
    def set_min_memory_slots_search(self, value: str):
        self.min_memory_slots_search = value

    @rx.event
    def set_min_max_memory_search(self, value: str):
        self.min_max_memory_search = value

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
        self.socket_search = ""
        self.chipset_search = ""
        self.form_factor_search = ""
        self.memory_type_search = ""
        self.min_memory_slots_search = ""
        self.min_max_memory_search = ""
        self.min_price_search = ""
        self.max_price_search = ""
        self.in_stock_only = False
        self.sort_choice = "Default"
        self.page_size = "20"

        return MotherboardState.load_motherboards

    @rx.event
    async def load_motherboards(self):
        if self.is_loading:
            return

        self.error_message = ""
        self.motherboards = []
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
            selected_sort = MOTHERBOARD_SORT_OPTIONS.get(
                self.sort_choice
            )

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

        exact_inputs = [
            ("socket", self.socket_search.strip(), "Socket", 30),
            ("chipset", self.chipset_search.strip(), "Chipset", 50),
            (
                "form_factor",
                self.form_factor_search.strip(),
                "Form factor",
                30,
            ),
            (
                "memory_type",
                self.memory_type_search.strip(),
                "Memory type",
                20,
            ),
        ]

        for parameter, text, label, maximum in exact_inputs:
            if not text:
                continue

            if len(text) > maximum:
                self.error_message = (
                    f"{label} must contain no more than "
                    f"{maximum} characters."
                )
                return

            params[parameter] = text

        integer_inputs = [
            (
                "min_memory_slots",
                self.min_memory_slots_search.strip(),
                "Minimum memory slots",
            ),
            (
                "min_max_memory_gb",
                self.min_max_memory_search.strip(),
                "Minimum supported RAM capacity",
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

        await self._fetch_motherboard_page(params)

    @rx.event
    async def next_page(self):
        if self.is_loading or self.next_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.next_offset

        self.is_loading = True
        yield

        await self._fetch_motherboard_page(params)

    @rx.event
    async def previous_page(self):
        if self.is_loading or self.previous_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.previous_offset

        self.is_loading = True
        yield

        await self._fetch_motherboard_page(params)

    async def _fetch_motherboard_page(
        self,
        params: dict[str, str | int | float | bool],
    ):
        self.error_message = ""
        self.motherboards = []
        self.total = 0
        self.page = 0
        self.total_pages = 0
        self.next_offset = None
        self.previous_offset = None

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://127.0.0.1:8000/motherboards/search/combined",
                    params=params,
                )
                response.raise_for_status()

            search_data = MotherboardSearchData.model_validate(
                response.json()
            )

            self.motherboards = search_data.results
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
                "The motherboard catalog is currently unavailable. "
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