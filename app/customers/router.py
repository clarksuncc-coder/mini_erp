from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.models import Customer, User
from app.rbac.scope import apply_customer_scope, assert_customer_access, get_data_scope, mask_customer_for_role
from app.schemas import CustomerOut, DataScopeResponse, Page

router = APIRouter(tags=["customers"])


@router.get("/me/data-scope", response_model=DataScopeResponse)
def data_scope(user: User = Depends(get_current_user)) -> DataScopeResponse:
    return get_data_scope(user)


@router.get("/customers", response_model=Page[CustomerOut])
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    # Intentionally ignored if client tries to pass orgId / salespersonId to escalate.
    org_id: Optional[int] = Query(None, alias="orgId", include_in_schema=False),
    salesperson_id: Optional[int] = Query(None, alias="salespersonId", include_in_schema=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Page[CustomerOut]:
    del org_id, salesperson_id  # discard client-supplied scope wideners

    base = apply_customer_scope(
        db.query(Customer).options(
            joinedload(Customer.organization),
            joinedload(Customer.salesperson),
        ),
        user,
    )
    total = base.count()
    rows = (
        base.order_by(Customer.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [CustomerOut.model_validate(mask_customer_for_role(c, user)) for c in rows]
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/customers/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = assert_customer_access(db, user, customer_id)
    # Ensure relationships loaded for masking helpers
    _ = customer.organization
    _ = customer.salesperson
    return CustomerOut.model_validate(mask_customer_for_role(customer, user))
