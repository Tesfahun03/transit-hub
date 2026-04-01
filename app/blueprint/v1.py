from fastapi import APIRouter
from app.api.v1.routes.companies import router as companies_router
from app.api.v1.routes.vehicles import router as vehicles_router
from app.api.v1.routes.contracts import router as contracts_router
from app.api.v1.routes.bookings import router as bookings_router
from app.api.v1.routes.commissions import router as commissions_router

api_v1_router = APIRouter()
api_v1_router.include_router(companies_router)
api_v1_router.include_router(vehicles_router)
api_v1_router.include_router(contracts_router)
api_v1_router.include_router(bookings_router)
api_v1_router.include_router(commissions_router)
