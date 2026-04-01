from fastapi import FastAPI
from app.core.config import settings
from app.blueprint.v1 import api_v1_router

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)


@app.get("/")
def root():
    return {"message": "Transport Logistics MVP API is running"}
