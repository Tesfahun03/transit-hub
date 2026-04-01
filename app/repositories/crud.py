from datetime import date
from typing import TypeVar, Generic, Type, Optional, List

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.database_tables import (
    Company, Passenger, VehicleOwner, Vehicle, Contract, Booking,
    BookingAllocation, AllocationPassenger, RoutePlan, CommissionPayment,
    VehicleStatus
)

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, obj_id):
        return db.get(self.model, obj_id)

    def list(self, db: Session, skip: int = 0, limit: int = 100):
        stmt = select(self.model).offset(skip).limit(limit)
        return db.execute(stmt).scalars().all()

    def create(self, db: Session, obj_in):
        db.add(obj_in)
        db.commit()
        db.refresh(obj_in)
        return obj_in

    def delete(self, db: Session, obj_id):
        obj = self.get(db, obj_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj


class CompanyRepository(BaseRepository[Company]):
    def __init__(self):
        super().__init__(Company)

    def get_with_passengers(self, db: Session, company_id):
        stmt = select(Company).where(Company.id == company_id)
        return db.execute(stmt).scalar_one_or_none()


class PassengerRepository(BaseRepository[Passenger]):
    def __init__(self):
        super().__init__(Passenger)


class VehicleOwnerRepository(BaseRepository[VehicleOwner]):
    def __init__(self):
        super().__init__(VehicleOwner)


class VehicleRepository(BaseRepository[Vehicle]):
    def __init__(self):
        super().__init__(Vehicle)

    def list_available(self, db: Session):
        stmt = select(Vehicle).where(Vehicle.status == VehicleStatus.available).order_by(Vehicle.max_passenger_capacity.asc())
        return db.execute(stmt).scalars().all()


class ContractRepository(BaseRepository[Contract]):
    def __init__(self):
        super().__init__(Contract)

    def get_by_company(self, db: Session, company_id):
        stmt = select(Contract).where(Contract.company_id == company_id).order_by(Contract.created_at.desc())
        return db.execute(stmt).scalars().first()


class BookingRepository(BaseRepository[Booking]):
    def __init__(self):
        super().__init__(Booking)


class BookingAllocationRepository(BaseRepository[BookingAllocation]):
    def __init__(self):
        super().__init__(BookingAllocation)


class AllocationPassengerRepository(BaseRepository[AllocationPassenger]):
    def __init__(self):
        super().__init__(AllocationPassenger)


class RoutePlanRepository(BaseRepository[RoutePlan]):
    def __init__(self):
        super().__init__(RoutePlan)


class CommissionRepository(BaseRepository[CommissionPayment]):
    def __init__(self):
        super().__init__(CommissionPayment)
