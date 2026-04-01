from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.api.v1.Schemas.schemas import ContractCreate, ContractRead
from app.api.v1.services.transport_service import ContractService
from app.models.database_tables import Contract

router = APIRouter(prefix="/contracts", tags=["Contracts"])


@router.post("/", response_model=ContractRead)
def create_contract(payload: ContractCreate, db: Session = Depends(get_db)):
    try:
        return ContractService.create_contract(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{contract_id}/activate", response_model=ContractRead)
def activate_contract(contract_id: str, db: Session = Depends(get_db)):
    try:
        return ContractService.activate_contract(db, contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{contract_id}", response_model=ContractRead)
def get_contract(contract_id: str, db: Session = Depends(get_db)):
    contract = db.get(Contract, contract_id)
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return contract
