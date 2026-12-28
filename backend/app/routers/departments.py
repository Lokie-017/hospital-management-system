from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.permissions import require_roles
from app.models.department import Department
from app.models.user import User, UserRole
from app.schemas.doctor import DepartmentCreate, DepartmentResponse


router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("", response_model=list[DepartmentResponse])
def list_departments(
    active_only: bool = True,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Department]:
    statement = select(Department)
    if active_only:
        statement = statement.where(Department.is_active == True)
    departments = db.scalars(
        statement.order_by(Department.name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(departments)


@router.post("", response_model=DepartmentResponse, status_code=201)
def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Department:
    if db.scalar(select(Department).where(Department.name == payload.name.strip())):
        raise HTTPException(status_code=409, detail="Department already exists")

    department = Department(
        name=payload.name.strip(),
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


@router.patch("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: UUID,
    payload: DepartmentCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=404, detail="Department not found")

    department.name = payload.name.strip()
    department.description = payload.description
    department.is_active = payload.is_active
    db.commit()
    db.refresh(department)
    return department
