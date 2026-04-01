from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.api.v1.Schemas.schemas import VehicleOwnerCreate, VehicleOwnerRead, VehicleCreate, VehicleRead
from app.api.v1.services.transport_service import VehicleService
from app.models.database_tables import VehicleOwner, Vehicle

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.post("/owners", response_model=VehicleOwnerRead)
def create_owner(payload: VehicleOwnerCreate, db: Session = Depends(get_db)):
    try:
        return VehicleService.create_owner(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/", response_model=VehicleRead)
def create_vehicle(payload: VehicleCreate, db: Session = Depends(get_db)):
    try:
        return VehicleService.create_vehicle(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/owners/{owner_id}", response_model=VehicleOwnerRead)
def get_owner(owner_id: str, db: Session = Depends(get_db)):
    owner = db.get(VehicleOwner, owner_id)
    if not owner:
        raise HTTPException(status_code=404, detail="Vehicle owner not found")
    return owner


@router.get("/{vehicle_id}", response_model=VehicleRead)
def get_vehicle(vehicle_id: str, db: Session = Depends(get_db)):
    vehicle = db.get(Vehicle, vehicle_id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle
