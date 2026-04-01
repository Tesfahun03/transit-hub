from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.database_tables import (
    Company, Passenger, VehicleOwner, Vehicle, Contract, Booking,
    BookingAllocation, AllocationPassenger, RoutePlan, CommissionPayment,
    ServiceType, BookingStatus, VehicleStatus, ContractStatus, CommissionCycle, PaymentStatus
)
from app.repositories.crud import (
    CompanyRepository, PassengerRepository, VehicleOwnerRepository, VehicleRepository,
    ContractRepository, BookingRepository, BookingAllocationRepository,
    AllocationPassengerRepository, RoutePlanRepository, CommissionRepository
)
from app.api.v1.Schemas.schemas import (
    CompanyCreate, VehicleOwnerCreate, VehicleCreate, ContractCreate,
    BookingCreate, CommissionPaymentCreate
)


company_repo = CompanyRepository()
passenger_repo = PassengerRepository()
vehicle_owner_repo = VehicleOwnerRepository()
vehicle_repo = VehicleRepository()
contract_repo = ContractRepository()
booking_repo = BookingRepository()
allocation_repo = BookingAllocationRepository()
allocation_passenger_repo = AllocationPassengerRepository()
route_repo = RoutePlanRepository()
commission_repo = CommissionRepository()


def _next_commission_date(start_date: date, cycle: CommissionCycle) -> date:
    if cycle == CommissionCycle.monthly:
        return start_date + timedelta(days=30)
    if cycle == CommissionCycle.quarterly:
        return start_date + timedelta(days=90)
    if cycle == CommissionCycle.six_month:
        return start_date + timedelta(days=180)
    return start_date + timedelta(days=365)


class CompanyService:
    @staticmethod
    def create_company(db: Session, payload: CompanyCreate):
        company = Company(
            company_name=payload.company_name,
            location=payload.location,
            total_passengers=payload.total_passengers,
            service_type=payload.service_type,
            notes=payload.notes,
        )
        db.add(company)
        db.flush()

        for p in payload.passengers:
            passenger = Passenger(
                company_id=company.id,
                full_name=p.full_name,
                pickup_address=p.pickup_address,
                latitude=p.latitude,
                longitude=p.longitude,
                pickup_order=p.pickup_order,
            )
            db.add(passenger)

        db.commit()
        db.refresh(company)
        return company


class VehicleService:
    @staticmethod
    def create_owner(db: Session, payload: VehicleOwnerCreate):
        owner = VehicleOwner(
            owner_name=payload.owner_name,
            phone=payload.phone,
            email=payload.email,
        )
        return vehicle_owner_repo.create(db, owner)

    @staticmethod
    def create_vehicle(db: Session, payload: VehicleCreate):
        owner = vehicle_owner_repo.get(db, payload.owner_id)
        if not owner:
            raise ValueError("Vehicle owner not found")

        vehicle = Vehicle(
            owner_id=payload.owner_id,
            license_plate=payload.license_plate,
            brand=payload.brand,
            model_year=payload.model_year,
            max_passenger_capacity=payload.max_passenger_capacity,
            status=VehicleStatus.available,
        )
        return vehicle_repo.create(db, vehicle)


class ContractService:
    @staticmethod
    def create_contract(db: Session, payload: ContractCreate):
        company = company_repo.get(db, payload.company_id)
        if not company:
            raise ValueError("Company not found")

        if payload.company_commission_percent + payload.supply_commission_percent > 100:
            raise ValueError("Commission split cannot exceed 100%")

        if payload.start_date and payload.end_date and payload.end_date < payload.start_date:
            raise ValueError("end_date cannot be earlier than start_date")

        contract = Contract(
            company_id=payload.company_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
            status=payload.status,
            commission_cycle=payload.commission_cycle,
            company_commission_percent=payload.company_commission_percent,
            supply_commission_percent=payload.supply_commission_percent,
            next_commission_date=_next_commission_date(payload.start_date, payload.commission_cycle),
            renewal_reminder_date=_next_commission_date(payload.start_date, payload.commission_cycle) - timedelta(days=7),
        )
        return contract_repo.create(db, contract)

    @staticmethod
    def activate_contract(db: Session, contract_id):
        contract = contract_repo.get(db, contract_id)
        if not contract:
            raise ValueError("Contract not found")
        contract.status = ContractStatus.active
        db.commit()
        db.refresh(contract)
        return contract


class BookingService:
    @staticmethod
    def create_booking(db: Session, payload: BookingCreate):
        company = company_repo.get(db, payload.company_id)
        if not company:
            raise ValueError("Company not found")

        passengers = db.query(Passenger).filter(Passenger.company_id == payload.company_id).order_by(Passenger.pickup_order.asc()).all()
        if not passengers:
            raise ValueError("Company has no passengers registered")

        active_contract = db.query(Contract).filter(
            Contract.company_id == payload.company_id,
            Contract.status == ContractStatus.active
        ).order_by(Contract.created_at.desc()).first()

        booking = Booking(
            company_id=payload.company_id,
            contract_id=active_contract.id if active_contract else None,
            service_date=payload.service_date,
            requested_vehicle_count=payload.requested_vehicle_count,
            total_passengers=len(passengers),
            status=BookingStatus.pending,
            route_input={
                "company_id": str(company.id),
                "company_location": company.location,
                "passengers": [
                    {
                        "id": str(p.id),
                        "name": p.full_name,
                        "pickup_address": p.pickup_address,
                        "lat": float(p.latitude) if p.latitude is not None else None,
                        "lng": float(p.longitude) if p.longitude is not None else None,
                        "pickup_order": p.pickup_order,
                    }
                    for p in passengers
                ],
            },
        )
        db.add(booking)
        db.flush()

        available_vehicles = vehicle_repo.list_available(db)
        if not available_vehicles:
            raise ValueError("No available vehicles")

        # MVP batching logic: fill vehicles based on capacity
        passenger_index = 0
        batch_number = 1
        route_payloads = []

        for vehicle in available_vehicles:
            if passenger_index >= len(passengers):
                break

            batch_passengers = passengers[passenger_index: passenger_index + vehicle.max_passenger_capacity]
            if not batch_passengers:
                break

            allocation = BookingAllocation(
                booking_id=booking.id,
                vehicle_id=vehicle.id,
                batch_number=batch_number,
                allocated_passenger_count=len(batch_passengers),
                status="assigned",
            )
            db.add(allocation)
            db.flush()

            for passenger in batch_passengers:
                db.add(AllocationPassenger(
                    allocation_id=allocation.id,
                    passenger_id=passenger.id,
                ))

            route_payloads.append({
                "vehicle_id": str(vehicle.id),
                "batch_number": batch_number,
                "pickup_points": [
                    {
                        "passenger_id": str(p.id),
                        "pickup_address": p.pickup_address,
                        "lat": float(p.latitude) if p.latitude is not None else None,
                        "lng": float(p.longitude) if p.longitude is not None else None,
                    }
                    for p in batch_passengers
                ],
            })

            vehicle.status = VehicleStatus.assigned
            passenger_index += len(batch_passengers)
            batch_number += 1

        if passenger_index < len(passengers):
            db.rollback()
            raise ValueError("Not enough vehicle capacity for all passengers")

        db.add(RoutePlan(
            booking_id=booking.id,
            allocation_id=booking.allocations[0].id if booking.allocations else None,
            vehicle_id=booking.allocations[0].vehicle_id if booking.allocations else None,
            route_data={"routes": route_payloads},
        ))

        booking.status = BookingStatus.confirmed
        db.commit()
        db.refresh(booking)
        return booking


class CommissionService:
    @staticmethod
    def create_commission(db: Session, payload: CommissionPaymentCreate):
        commission = CommissionPayment(
            contract_id=payload.contract_id,
            booking_id=payload.booking_id,
            cycle_start=payload.cycle_start,
            cycle_end=payload.cycle_end,
            due_date=payload.due_date,
            amount=payload.amount,
            status=PaymentStatus.pending,
        )
        return commission_repo.create(db, commission)

    @staticmethod
    def mark_paid(db: Session, commission_id):
        commission = commission_repo.get(db, commission_id)
        if not commission:
            raise ValueError("Commission payment not found")
        commission.status = PaymentStatus.paid
        commission.paid_at = date.today()
        db.commit()
        db.refresh(commission)
        return commission
