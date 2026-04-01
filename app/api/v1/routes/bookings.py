from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.api.v1.Schemas.schemas import BookingCreate, BookingRead, BookingDetailRead
from app.api.v1.services.transport_service import BookingService
from app.models.database_tables import Booking

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("/", response_model=BookingRead)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    try:
        return BookingService.create_booking(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{booking_id}", response_model=BookingDetailRead)
def get_booking(booking_id: str, db: Session = Depends(get_db)):
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking
