"""Power supply catalogue data models, search filters, and pagination state."""

import math

import httpx
import reflex as rx
from pydantic import BaseModel, ValidationError

class PowerSupplyData(BaseModel):
    id: int
    category: str
    manufacturer: str
    model: str
    price: float | None = None
    stock: int | None = None
    wattage: int
    form_factor: str
    efficiency_rating: str | None = None
    modularity: str


class PowerSupplySearchData(BaseModel):
    total: int
    limit: int
    offset: int
    page: int
    total_pages: int
    has_more: bool
    next_offset: int | None = None
    previous_offset: int | None = None
    results: list[PowerSupplyData]


POWER_SUPPLY_SORT_OPTIONS = {
    "Price: low to high": ("price", "asc"),
    "Price: high to low": ("price", "desc"),
    "Stock: low to high": ("stock", "asc"),
    "Stock: high to low": ("stock", "desc"),
    "Manufacturer: A to Z": ("manufacturer", "asc"),
    "Manufacturer: Z to A": ("manufacturer", "desc"),
    "Model: A to Z": ("model", "asc"),
    "Model: Z to A": ("model", "desc"),
    "Wattage: low to high": ("wattage", "asc"),
    "Wattage: high to low": ("wattage", "desc"),
}


class PowerSupplyState(rx.State):
    power_supply_items: list[PowerSupplyData] = []
    total: int = 0
    page: int = 0
    total_pages: int = 0
    next_offset: int | None = None
    previous_offset: int | None = None
    page_size: str = "20"

    manufacturer_search: str = ""
    model_search: str = ""
    form_factor_search: str = ""
    efficiency_rating_search: str = ""
    modularity_search: str = ""
    min_wattage_search: str = ""
    max_wattage_search: str = ""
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
    def set_form_factor_search(self, value: str):
        self.form_factor_search = value

    @rx.event
    def set_efficiency_rating_search(self, value: str):
        self.efficiency_rating_search = value

    @rx.event
    def set_modularity_search(self, value: str):
        self.modularity_search = value

    @rx.event
    def set_min_wattage_search(self, value: str):
        self.min_wattage_search = value

    @rx.event
    def set_max_wattage_search(self, value: str):
        self.max_wattage_search = value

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
        self.form_factor_search = ""
        self.efficiency_rating_search = ""
        self.modularity_search = ""
        self.min_wattage_search = ""
        self.max_wattage_search = ""
        self.min_price_search = ""
        self.max_price_search = ""
        self.in_stock_only = False
        self.sort_choice = "Default"
        self.page_size = "20"

        return PowerSupplyState.load_power_supplies

    @rx.event
    async def load_power_supplies(self):
        if self.is_loading:
            return

        self.error_message = ""
        self.power_supply_items = []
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
            selected_sort = POWER_SUPPLY_SORT_OPTIONS.get(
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
            (
                "form_factor",
                self.form_factor_search.strip(),
                "Form factor",
                30,
            ),
            (
                "efficiency_rating",
                self.efficiency_rating_search.strip(),
                "Efficiency rating",
                50,
            ),
            (
                "modularity",
                self.modularity_search.strip(),
                "Modularity",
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

            if parameter == "modularity":
                if text.lower() not in (
                    "non-modular",
                    "semi-modular",
                    "fully modular",
                ):
                    self.error_message = (
                        "Modularity must be non-modular, "
                        "semi-modular or fully modular."
                    )
                    return

            params[parameter] = text

        integer_inputs = [
            (
                "min_wattage",
                self.min_wattage_search.strip(),
                "Minimum wattage",
            ),
            (
                "max_wattage",
                self.max_wattage_search.strip(),
                "Maximum wattage",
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

        if "min_wattage" in params and "max_wattage" in params:
            if params["min_wattage"] > params["max_wattage"]:
                self.error_message = (
                    "Minimum wattage cannot be greater than maximum wattage."
                )
                return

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

        await self._fetch_power_supply_page(params)

    @rx.event
    async def next_page(self):
        if self.is_loading or self.next_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.next_offset

        self.is_loading = True
        yield

        await self._fetch_power_supply_page(params)

    @rx.event
    async def previous_page(self):
        if self.is_loading or self.previous_offset is None:
            return

        params = self._search_params.copy()
        params["offset"] = self.previous_offset

        self.is_loading = True
        yield

        await self._fetch_power_supply_page(params)

    async def _fetch_power_supply_page(
        self,
        params: dict[str, str | int | float | bool],
    ):
        self.error_message = ""
        self.power_supply_items = []
        self.total = 0
        self.page = 0
        self.total_pages = 0
        self.next_offset = None
        self.previous_offset = None

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://127.0.0.1:8000/power-supplies/search/combined",
                    params=params,
                )
                response.raise_for_status()

            search_data = PowerSupplySearchData.model_validate(
                response.json()
            )

            self.power_supply_items = search_data.results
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
                "The power supply catalog is currently unavailable. "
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