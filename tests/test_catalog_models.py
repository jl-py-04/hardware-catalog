"""Validate catalog request models without a database or external services."""

import pytest
from pydantic import ValidationError

from case_fan_models import CaseFanCreate, CaseFanReplace, CaseFanUpdate
from case_models import CaseCreate, CaseReplace, CaseUpdate
from cpu_cooler_models import CPUCoolerCreate, CPUCoolerReplace, CPUCoolerUpdate
from cpu_models import CPUCreate, CPUReplace, CPUUpdate
from gpu_models import GPUCreate, GPUReplace, GPUUpdate
from motherboard_models import (
    MotherboardCreate,
    MotherboardReplace,
    MotherboardUpdate,
)
from power_supply_models import (
    PowerSupplyCreate,
    PowerSupplyReplace,
    PowerSupplyUpdate,
)
from ram_models import RAMCreate, RAMReplace, RAMUpdate
from storage_models import StorageCreate, StorageReplace, StorageUpdate


BASE_DATA = {
    "category": "Test category",
    "manufacturer": "Test vendor",
    "model": "Test model",
    "price": 125.5,
    "stock": 3,
}

MODEL_CASES = (
    ((CPUCreate, CPUReplace, CPUUpdate), {}),
    ((GPUCreate, GPUReplace, GPUUpdate), {}),
    (
        (MotherboardCreate, MotherboardReplace, MotherboardUpdate),
        {
            "socket": "AM5",
            "chipset": "B650",
            "form_factor": "ATX",
            "memory_type": "DDR5",
            "memory_slots": 4,
            "max_memory_gb": 128,
        },
    ),
    (
        (RAMCreate, RAMReplace, RAMUpdate),
        {"memory_type": "DDR5", "capacity_gb": 32, "speed_mts": 6000, "modules": 2},
    ),
    (
        (StorageCreate, StorageReplace, StorageUpdate),
        {
            "storage_type": "SSD",
            "capacity_gb": 1000,
            "interface": "PCIe",
            "form_factor": "M.2",
        },
    ),
    (
        (PowerSupplyCreate, PowerSupplyReplace, PowerSupplyUpdate),
        {"wattage": 750, "form_factor": "ATX", "modularity": "fully modular"},
    ),
    (
        (CaseCreate, CaseReplace, CaseUpdate),
        {
            "case_type": "Mid tower",
            "motherboard_form_factors": ["ATX"],
            "psu_form_factors": ["ATX"],
        },
    ),
    (
        (CPUCoolerCreate, CPUCoolerReplace, CPUCoolerUpdate),
        {"cooler_type": "Air", "supported_sockets": ["AM5"]},
    ),
    (
        (CaseFanCreate, CaseFanReplace, CaseFanUpdate),
        {"size_mm": 120, "max_rpm": 1800, "pwm": False},
    ),
)


def model_parameters():
    for models, specific_fields in MODEL_CASES:
        create_model, replace_model, update_model = models
        full_data = {**BASE_DATA, **specific_fields}
        yield pytest.param(create_model, full_data.copy(), id=create_model.__name__)
        yield pytest.param(replace_model, full_data.copy(), id=replace_model.__name__)
        yield pytest.param(
            update_model,
            {"price": BASE_DATA["price"], "stock": BASE_DATA["stock"]},
            id=update_model.__name__,
        )


MODEL_PARAMETERS = list(model_parameters())
UPDATE_PARAMETERS = [
    pytest.param(models[2], id=models[2].__name__) for models, _ in MODEL_CASES
]
NONFINITE_PRICES = (
    pytest.param(float("nan"), id="nan"),
    pytest.param(float("inf"), id="positive-infinity"),
    pytest.param(float("-inf"), id="negative-infinity"),
)


def assert_invalid_field(model, data, field):
    with pytest.raises(ValidationError) as error:
        model.model_validate(data)
    assert any(issue["loc"] == (field,) for issue in error.value.errors()), (
        f"Expected a validation error for {field}."
    )


@pytest.mark.parametrize("model,data", MODEL_PARAMETERS)
def test_accepts_valid_values(model, data):
    result = model.model_validate(data)
    assert result.price == 125.5
    assert result.stock == 3


@pytest.mark.parametrize("model,data", MODEL_PARAMETERS)
def test_accepts_zero_price_and_stock(model, data):
    result = model.model_validate({**data, "price": 0.0, "stock": 0})
    assert result.price == 0.0
    assert result.stock == 0


@pytest.mark.parametrize("model,data", MODEL_PARAMETERS)
@pytest.mark.parametrize("price", NONFINITE_PRICES)
def test_rejects_nonfinite_prices(model, data, price):
    assert_invalid_field(model, {**data, "price": price}, "price")


@pytest.mark.parametrize("model,data", MODEL_PARAMETERS)
def test_rejects_negative_prices(model, data):
    assert_invalid_field(model, {**data, "price": -0.01}, "price")


@pytest.mark.parametrize("model,data", MODEL_PARAMETERS)
def test_rejects_negative_stock(model, data):
    assert_invalid_field(model, {**data, "stock": -1}, "stock")


@pytest.mark.parametrize("model", UPDATE_PARAMETERS)
def test_partial_stock_update_keeps_only_the_supplied_field(model):
    result = model.model_validate({"stock": 0})
    assert result.model_dump(exclude_unset=True) == {"stock": 0}