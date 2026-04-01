from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.api.v1.Schemas.schemas import CommissionPaymentCreate, CommissionPaymentRead
from app.api.v1.services.transport_service import CommissionService
from app.models.database_tables import CommissionPayment

router = APIRouter(prefix="/commissions", tags=["Commissions"])


@router.post("/", response_model=CommissionPaymentRead)
def create_commission(payload: CommissionPaymentCreate, db: Session = Depends(get_db)):
    try:
        return CommissionService.create_commission(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{commission_id}/paid", response_model=CommissionPaymentRead)
def mark_paid(commission_id: str, db: Session = Depends(get_db)):
    try:
        return CommissionService.mark_paid(db, commission_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{commission_id}", response_model=CommissionPaymentRead)
def get_commission(commission_id: str, db: Session = Depends(get_db)):
    commission = db.get(CommissionPayment, commission_id)
    if not commission:
        raise HTTPException(status_code=404, detail="Commission not found")
    return commission
