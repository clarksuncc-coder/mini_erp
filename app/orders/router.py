from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_current_user
from app.errors import bad_request, forbidden
from app.models import Customer, Order, User
from app.rbac.scope import apply_order_scope, assert_customer_access, assert_order_access
from app.schemas import OrderCreate, OrderOut, Page

router = APIRouter(tags=["orders"])


def _to_order_out(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        order_no=order.order_no,
        customer_id=order.customer_id,
        customer_name=order.customer.name if order.customer else None,
        salesperson_id=order.salesperson_id,
        salesperson_name=order.salesperson.display_name if order.salesperson else None,
        org_id=order.org_id,
        org_name=order.customer.organization.name if order.customer and order.customer.organization else None,
        status=order.status,  # type: ignore[arg-type]
        amount=order.amount,
        currency=order.currency,
        remark=order.remark,
        created_at=order.created_at,
    )


@router.get("/orders", response_model=Page[OrderOut])
def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    customer_id: Optional[int] = Query(None, alias="customerId"),
    status: Optional[str] = Query(None),
    # Discard client escalate params
    org_id: Optional[int] = Query(None, alias="orgId", include_in_schema=False),
    salesperson_id: Optional[int] = Query(None, alias="salespersonId", include_in_schema=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Page[OrderOut]:
    del org_id, salesperson_id

    base = apply_order_scope(
        db.query(Order).options(
            joinedload(Order.customer).joinedload(Customer.organization),
            joinedload(Order.salesperson),
        ),
        user,
    )
    if customer_id is not None:
        # Still must be within scope; assert access first
        assert_customer_access(db, user, customer_id)
        base = base.filter(Order.customer_id == customer_id)
    if status is not None:
        if status not in {"draft", "submitted", "approved"}:
            raise bad_request("status must be draft|submitted|approved")
        base = base.filter(Order.status == status)

    total = base.count()
    rows = base.order_by(Order.id).offset((page - 1) * page_size).limit(page_size).all()
    return Page(
        items=[_to_order_out(o) for o in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderOut:
    order = assert_order_access(db, user, order_id)
    _ = order.customer
    if order.customer:
        _ = order.customer.organization
    _ = order.salesperson
    return _to_order_out(order)


@router.post("/orders", response_model=OrderOut, status_code=201)
def create_order(
    body: OrderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderOut:
    if user.role == "finance":
        raise forbidden("Finance role cannot create orders")

    customer = assert_customer_access(db, user, body.customer_id)

    # sales may only create for customers already in their scope (asserted above)
    if user.role == "sales" and customer.org_id != user.org_id:
        raise forbidden("Cannot create order for customer outside your organization")

    salesperson_id = user.id if user.role == "sales" else customer.salesperson_id
    if user.role == "admin":
        salesperson_id = customer.salesperson_id

    order_no = f"SO{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{customer.id:03d}"
    order = Order(
        order_no=order_no,
        customer_id=customer.id,
        salesperson_id=salesperson_id,
        org_id=customer.org_id,
        status=body.status,
        amount=body.amount,
        currency=body.currency,
        remark=body.remark,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    _ = order.customer
    if order.customer:
        _ = order.customer.organization
    _ = order.salesperson
    return _to_order_out(order)
