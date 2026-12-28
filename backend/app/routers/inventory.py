from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.permissions import require_roles
from app.models.inventory import (
    InventoryItem,
    InventoryTransaction,
)
from app.models.user import User, UserRole
from app.schemas.operational import (
    InventoryCreate,
    InventoryMovement,
    InventoryResponse,
    InventoryUpdate,
)


router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.post("/items", response_model=InventoryResponse, status_code=201)
def create_inventory_item(
    payload: InventoryCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> InventoryItem:
    if db.scalar(select(InventoryItem).where(InventoryItem.item_name == payload.item_name.strip())):
        raise HTTPException(status_code=409, detail="Inventory item already exists")
    item = InventoryItem(
        item_name=payload.item_name.strip(),
        category=payload.category.strip(),
        quantity=payload.quantity,
        unit=payload.unit.strip(),
        supplier=payload.supplier,
        expiry_date=payload.expiry_date,
        minimum_stock_level=payload.minimum_stock_level,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/items", response_model=list[InventoryResponse])
def list_inventory(
    low_stock_only: bool = False,
    expired_only: bool = False,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[InventoryItem]:
    statement = select(InventoryItem)
    if low_stock_only:
        statement = statement.where(
            InventoryItem.quantity <= InventoryItem.minimum_stock_level
        )
    if expired_only:
        statement = statement.where(
            InventoryItem.expiry_date != None,
            InventoryItem.expiry_date < date.today(),
        )
    items = db.scalars(statement.order_by(InventoryItem.item_name)).all()
    return list(items)


@router.patch("/items/{item_id}", response_model=InventoryResponse)
def update_inventory_item(
    item_id: UUID,
    payload: InventoryUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> InventoryItem:
    item = db.get(InventoryItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(item)
    return item


@router.post("/items/{item_id}/movements", response_model=InventoryResponse)
def record_stock_movement(
    item_id: UUID,
    payload: InventoryMovement,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> InventoryItem:
    item = db.get(InventoryItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    if payload.quantity_change == 0:
        raise HTTPException(status_code=422, detail="Quantity change cannot be zero")
    quantity_after = item.quantity + payload.quantity_change
    if quantity_after < 0:
        raise HTTPException(status_code=409, detail="Insufficient stock")

    item.quantity = quantity_after
    db.add(InventoryTransaction(
        item_id=item.id,
        transaction_type=payload.transaction_type,
        quantity_change=payload.quantity_change,
        quantity_after=quantity_after,
        note=payload.note,
    ))
    db.commit()
    db.refresh(item)
    return item
