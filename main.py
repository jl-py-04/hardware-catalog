"""FastAPI application setup and status endpoint."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from api_errors import request_validation_error_handler
from api_models import APIMessage
from cpu_routes import router as cpu_router
from gpu_routes import router as gpu_router
from motherboard_routes import router as motherboard_router
from ram_routes import router as ram_router
from storage_routes import router as storage_router
from power_supply_routes import router as power_supply_router
from case_routes import router as case_router
from cpu_cooler_routes import router as cpu_cooler_router
from case_fan_routes import router as case_fan_router
from auth_routes import router as auth_router
from catalog_chat_routes import router as chat_router


app = FastAPI()

app.add_exception_handler(
    RequestValidationError,
    request_validation_error_handler,
)
app.include_router(cpu_router)
app.include_router(gpu_router)
app.include_router(motherboard_router)
app.include_router(ram_router)
app.include_router(storage_router)
app.include_router(power_supply_router)
app.include_router(case_router)
app.include_router(cpu_cooler_router)
app.include_router(case_fan_router)
app.include_router(auth_router)
app.include_router(chat_router)


@app.get("/", response_model=APIMessage, summary="API status", tags=["Status"])
def start():
    return {"message": "Hardware API is running"}