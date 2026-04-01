from datetime import date, datetime
from uuid import UUID
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field, EmailStr

from app.models.database_tables import (
    ServiceType, BookingStatus, VehicleStatus, ContractStatus,
    CommissionCycle, PaymentStatus
)


# -------- PASSENGERS --------
class PassengerCreate(BaseModel):
    full_name: Optional[str] = None
    pickup_address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    pickup_order: int = 1


class PassengerRead(PassengerCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


# -------- COMPANIES --------
class CompanyCreate(BaseModel):
    company_name: str
    location: str
    total_passengers: int = Field(ge=1)
    service_type: ServiceType
    notes: Optional[str] = None
    passengers: List[PassengerCreate] = []


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_name: str
    location: str
    total_passengers: int
    service_type: ServiceType
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CompanyDetailRead(CompanyRead):
    passengers: List[PassengerRead] = []


# -------- VEHICLE OWNERS / VEHICLES --------
class VehicleOwnerCreate(BaseModel):
    owner_name: str
    phone: Optional[str] = None
    email: Optional[EmailStr] = None


class VehicleOwnerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    owner_name: str
    phone: Optional[str] = None
    email: Optional[str] = None


class VehicleCreate(BaseModel):
    owner_id: UUID
    license_plate: str
    brand: str
    model_year: int
    max_passenger_capacity: int = Field(ge=1)


class VehicleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    owner_id: UUID
    license_plate: str
    brand: str
    model_year: int
    max_passenger_capacity: int
    status: VehicleStatus


# -------- CONTRACTS --------
class ContractCreate(BaseModel):
    company_id: UUID
    start_date: date
    end_date: Optional[date] = None
    status: ContractStatus = ContractStatus.active
    commission_cycle: CommissionCycle
    company_commission_percent: float = Field(ge=0)
    supply_commission_percent: float = Field(ge=0)


class ContractRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    start_date: date
    end_date: Optional[date]
    status: ContractStatus
    commission_cycle: CommissionCycle
    company_commission_percent: float
    supply_commission_percent: float
    next_commission_date: Optional[date]
    renewal_reminder_date: Optional[date]


# -------- BOOKINGS / ALLOCATION --------
class BookingCreate(BaseModel):
    company_id: UUID
    service_date: date
    requested_vehicle_count: Optional[int] = None


class AllocationPassengerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    passenger_id: UUID


class BookingAllocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    booking_id: UUID
    vehicle_id: UUID
    batch_number: int
    allocated_passenger_count: int
    status: str
    passengers: List[AllocationPassengerRead] = []


class RoutePlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    booking_id: UUID
    allocation_id: UUID
    vehicle_id: UUID
    route_data: dict
    optimized_at: datetime


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    company_id: UUID
    contract_id: Optional[UUID]
    service_date: date
    requested_vehicle_count: Optional[int]
    total_passengers: int
    status: BookingStatus
    route_input: Optional[dict]


class BookingDetailRead(BookingRead):
    allocations: List[BookingAllocationRead] = []
    route_plans: List[RoutePlanRead] = []


# -------- COMMISSIONS --------
class CommissionPaymentCreate(BaseModel):
    contract_id: Optional[UUID] = None
    booking_id: Optional[UUID] = None
    cycle_start: date
    cycle_end: date
    due_date: date
    amount: float


class CommissionPaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    contract_id: Optional[UUID]
    booking_id: Optional[UUID]
    cycle_start: date
    cycle_end: date
    due_date: date
    amount: float
    status: PaymentStatus
    paid_at: Optional[datetime]
