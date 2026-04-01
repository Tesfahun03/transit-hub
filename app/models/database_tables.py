import uuid
from datetime import datetime, date
from enum import Enum

from sqlalchemy import (
    String, Integer, DateTime, Date, ForeignKey, Enum as SQLEnum,
    Numeric, Text, Boolean, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.core.database import Base


class ServiceType(str, Enum):
    permanent = "permanent"
    contract = "contract"
    one_time = "one_time"


class BookingStatus(str, Enum):
    pending = "pending"
    matched = "matched"
    confirmed = "confirmed"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class VehicleStatus(str, Enum):
    available = "available"
    assigned = "assigned"
    inactive = "inactive"


class ContractStatus(str, Enum):
    draft = "draft"
    active = "active"
    expiring = "expiring"
    expired = "expired"
    cancelled = "cancelled"


class CommissionCycle(str, Enum):
    monthly = "monthly"
    quarterly = "quarterly"
    six_month = "six_month"
    yearly = "yearly"


class PaymentStatus(str, Enum):
    pending = "pending"
    paid = "paid"
    overdue = "overdue"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Company(Base, TimestampMixin):
    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)

    total_passengers: Mapped[int] = mapped_column(Integer, nullable=False)
    service_type: Mapped[ServiceType] = mapped_column(SQLEnum(ServiceType, name="service_type"), nullable=False)

    # optional business metadata
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    passengers = relationship("Passenger", back_populates="company", cascade="all, delete-orphan")
    contracts = relationship("Contract", back_populates="company", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="company", cascade="all, delete-orphan")


class Passenger(Base, TimestampMixin):
    __tablename__ = "passengers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)

    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pickup_address: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(10, 7), nullable=True)
    pickup_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    company = relationship("Company", back_populates="passengers")
    allocation_links = relationship("AllocationPassenger", back_populates="passenger", cascade="all, delete-orphan")


class VehicleOwner(Base, TimestampMixin):
    __tablename__ = "vehicle_owners"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    vehicles = relationship("Vehicle", back_populates="owner", cascade="all, delete-orphan")


class Vehicle(Base, TimestampMixin):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vehicle_owners.id", ondelete="CASCADE"), nullable=False)

    license_plate: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model_year: Mapped[int] = mapped_column(Integer, nullable=False)
    max_passenger_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[VehicleStatus] = mapped_column(SQLEnum(VehicleStatus, name="vehicle_status"), nullable=False, default=VehicleStatus.available)

    owner = relationship("VehicleOwner", back_populates="vehicles")
    allocations = relationship("BookingAllocation", back_populates="vehicle")


class Contract(Base, TimestampMixin):
    __tablename__ = "contracts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)

    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[ContractStatus] = mapped_column(SQLEnum(ContractStatus, name="contract_status"), nullable=False, default=ContractStatus.draft)

    commission_cycle: Mapped[CommissionCycle] = mapped_column(SQLEnum(CommissionCycle, name="commission_cycle"), nullable=False)
    company_commission_percent: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    supply_commission_percent: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)

    next_commission_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    renewal_reminder_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    company = relationship("Company", back_populates="contracts")
    bookings = relationship("Booking", back_populates="contract")
    commission_payments = relationship("CommissionPayment", back_populates="contract")


class Booking(Base, TimestampMixin):
    __tablename__ = "bookings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    contract_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL"), nullable=True)

    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    requested_vehicle_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_passengers: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[BookingStatus] = mapped_column(SQLEnum(BookingStatus, name="booking_status"), nullable=False, default=BookingStatus.pending)

    route_input: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    company = relationship("Company", back_populates="bookings")
    contract = relationship("Contract", back_populates="bookings")
    allocations = relationship("BookingAllocation", back_populates="booking", cascade="all, delete-orphan")
    route_plans = relationship("RoutePlan", back_populates="booking", cascade="all, delete-orphan")
    commission_payments = relationship("CommissionPayment", back_populates="booking")


class BookingAllocation(Base, TimestampMixin):
    __tablename__ = "booking_allocations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False)

    batch_number: Mapped[int] = mapped_column(Integer, nullable=False)
    allocated_passenger_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="assigned")

    booking = relationship("Booking", back_populates="allocations")
    vehicle = relationship("Vehicle", back_populates="allocations")
    passengers = relationship("AllocationPassenger", back_populates="allocation", cascade="all, delete-orphan")
    route_plan = relationship("RoutePlan", back_populates="allocation", uselist=False)


class AllocationPassenger(Base, TimestampMixin):
    __tablename__ = "allocation_passengers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    allocation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("booking_allocations.id", ondelete="CASCADE"), nullable=False)
    passenger_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("passengers.id", ondelete="CASCADE"), nullable=False)

    allocation = relationship("BookingAllocation", back_populates="passengers")
    passenger = relationship("Passenger", back_populates="allocation_links")


class RoutePlan(Base, TimestampMixin):
    __tablename__ = "route_plans"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False)
    allocation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("booking_allocations.id", ondelete="CASCADE"), nullable=False)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False)

    route_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    optimized_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    booking = relationship("Booking", back_populates="route_plans")
    allocation = relationship("BookingAllocation", back_populates="route_plan")
    vehicle = relationship("Vehicle")


class CommissionPayment(Base, TimestampMixin):
    __tablename__ = "commission_payments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("contracts.id", ondelete="SET NULL"), nullable=True)
    booking_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)

    cycle_start: Mapped[date] = mapped_column(Date, nullable=False)
    cycle_end: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)

    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[PaymentStatus] = mapped_column(SQLEnum(PaymentStatus, name="payment_status"), nullable=False, default=PaymentStatus.pending)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    contract = relationship("Contract", back_populates="commission_payments")
    booking = relationship("Booking", back_populates="commission_payments")
