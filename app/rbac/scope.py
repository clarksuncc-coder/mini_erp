from __future__ import annotations

from sqlalchemy.orm import Query, Session

from app.errors import forbidden
from app.models import Customer, Order, User
from app.schemas import DataScopeResponse


def get_data_scope(user: User) -> DataScopeResponse:
    org_name = user.organization.name if user.organization else None
    salesperson_id = user.id if user.scope_type in ("org", "self") and user.role == "sales" else None
    # sales with org scope: filter by org_id; keep salesperson_id for context
    if user.role == "sales" and user.scope_type == "org":
        salesperson_id = user.id
    elif user.role == "sales" and user.scope_type == "self":
        salesperson_id = user.id
    else:
        salesperson_id = None

    return DataScopeResponse(
        scope_type=user.scope_type,  # type: ignore[arg-type]
        org_id=user.org_id,
        org_name=org_name,
        salesperson_id=salesperson_id if user.role == "sales" else None,
        role=user.role,  # type: ignore[arg-type]
    )


def apply_customer_scope(query: Query, user: User) -> Query:
    """Server-side customer filter. Client cannot widen scope."""
    if user.role in ("admin", "finance") or user.scope_type == "all":
        return query
    if user.scope_type == "org":
        if user.org_id is None:
            raise forbidden("Sales user has no organization assigned")
        return query.filter(Customer.org_id == user.org_id)
    if user.scope_type == "self":
        return query.filter(Customer.salesperson_id == user.id)
    raise forbidden("Unknown data scope")


def apply_order_scope(query: Query, user: User) -> Query:
    """Server-side order filter. Client cannot widen scope."""
    if user.role in ("admin", "finance") or user.scope_type == "all":
        return query
    if user.scope_type == "org":
        if user.org_id is None:
            raise forbidden("Sales user has no organization assigned")
        return query.filter(Order.org_id == user.org_id)
    if user.scope_type == "self":
        return query.filter(Order.salesperson_id == user.id)
    raise forbidden("Unknown data scope")


def assert_customer_access(db: Session, user: User, customer_id: int) -> Customer:
    query = apply_customer_scope(db.query(Customer), user).filter(Customer.id == customer_id)
    customer = query.first()
    if customer is None:
        # Distinguish not-found vs forbidden carefully for agents:
        # if record exists but out of scope → 403; else 404.
        exists = db.query(Customer.id).filter(Customer.id == customer_id).first()
        if exists:
            raise forbidden(f"No permission to access customer {customer_id}")
        from app.errors import not_found

        raise not_found(f"Customer {customer_id} not found")
    return customer


def assert_order_access(db: Session, user: User, order_id: int) -> Order:
    query = apply_order_scope(db.query(Order), user).filter(Order.id == order_id)
    order = query.first()
    if order is None:
        exists = db.query(Order.id).filter(Order.id == order_id).first()
        if exists:
            raise forbidden(f"No permission to access order {order_id}")
        from app.errors import not_found

        raise not_found(f"Order {order_id} not found")
    return order


def mask_customer_for_role(customer: Customer, user: User) -> dict:
    """Finance can see customers in list/detail but sensitive contact fields are masked."""
    org_name = customer.organization.name if customer.organization else None
    salesperson_name = customer.salesperson.display_name if customer.salesperson else None
    data = {
        "id": customer.id,
        "code": customer.code,
        "name": customer.name,
        "contact_name": customer.contact_name,
        "contact_phone": customer.contact_phone,
        "contact_email": customer.contact_email,
        "address": customer.address,
        "org_id": customer.org_id,
        "org_name": org_name,
        "salesperson_id": customer.salesperson_id,
        "salesperson_name": salesperson_name,
        "created_at": customer.created_at,
    }
    if user.role == "finance":
        data["contact_phone"] = _mask_phone(customer.contact_phone)
        data["contact_email"] = _mask_email(customer.contact_email)
        data["address"] = "***"
        data["contact_name"] = _mask_name(customer.contact_name)
    return data


def _mask_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) < 7:
        return "***"
    return f"{digits[:3]}****{digits[-4:]}"


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if not local:
        return f"***@{domain}"
    return f"{local[0]}***@{domain}"


def _mask_name(name: str) -> str:
    if not name:
        return "***"
    return name[0] + "*" * max(len(name) - 1, 1)
