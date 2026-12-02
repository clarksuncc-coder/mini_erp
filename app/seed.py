"""Seed demo organizations, users, customers and orders."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.auth.security import hash_password
from app.models import Customer, Order, Organization, User

SEED_PASSWORD_PLAIN = {
    "admin": "admin123",
    "sales1": "sales123",
    "sales2": "sales123",
    "finance": "fin123",
}


def seed_if_empty(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    east = Organization(name="华东销售", code="EAST")
    south = Organization(name="华南销售", code="SOUTH")
    db.add_all([east, south])
    db.flush()

    admin = User(
        username="admin",
        display_name="系统管理员",
        password_hash=hash_password(SEED_PASSWORD_PLAIN["admin"]),
        role="admin",
        scope_type="all",
        org_id=None,
    )
    sales1 = User(
        username="sales1",
        display_name="张华东",
        password_hash=hash_password(SEED_PASSWORD_PLAIN["sales1"]),
        role="sales",
        scope_type="org",
        org_id=east.id,
    )
    sales2 = User(
        username="sales2",
        display_name="李华南",
        password_hash=hash_password(SEED_PASSWORD_PLAIN["sales2"]),
        role="sales",
        scope_type="org",
        org_id=south.id,
    )
    finance = User(
        username="finance",
        display_name="王财务",
        password_hash=hash_password(SEED_PASSWORD_PLAIN["finance"]),
        role="finance",
        scope_type="all",
        org_id=None,
    )
    db.add_all([admin, sales1, sales2, finance])
    db.flush()

    east_customers = _make_customers(east.id, sales1.id, "E", "华东", phone_prefix="1381")
    south_customers = _make_customers(south.id, sales2.id, "S", "华南", phone_prefix="1392")
    db.add_all(east_customers + south_customers)
    db.flush()

    statuses = ["draft", "submitted", "approved"]
    orders: list[Order] = []
    seq = 1

    # 每部门 12 单，共 24 单（落在 15～30 要求内）
    for customers, salesperson_id, org_id, prefix in (
        (east_customers, sales1.id, east.id, "E"),
        (south_customers, sales2.id, south.id, "S"),
    ):
        for i in range(12):
            customer = customers[i % len(customers)]
            orders.append(
                Order(
                    order_no=f"SO-{prefix}-{seq:04d}",
                    customer_id=customer.id,
                    salesperson_id=salesperson_id,
                    org_id=org_id,
                    status=statuses[i % 3],
                    amount=round(1000 + seq * 137.5, 2),
                    currency="CNY",
                    remark=f"种子订单 {prefix}-{seq}",
                )
            )
            seq += 1

    db.add_all(orders)
    db.commit()


def _make_customers(
    org_id: int,
    salesperson_id: int,
    prefix: str,
    region: str,
    phone_prefix: str,
) -> list[Customer]:
    names = [
        f"{region}科技有限公司",
        f"{region}贸易有限公司",
        f"{region}制造股份公司",
        f"{region}供应链有限公司",
        f"{region}数字服务公司",
    ]
    customers: list[Customer] = []
    for i, name in enumerate(names, start=1):
        customers.append(
            Customer(
                code=f"C-{prefix}-{i:03d}",
                name=name,
                contact_name=f"联系人{prefix}{i}",
                contact_phone=f"{phone_prefix}{i:03d}{8000 + i}",
                contact_email=f"contact{i}@{prefix.lower()}.example.com",
                address=f"{region}示范路 {i}00 号",
                org_id=org_id,
                salesperson_id=salesperson_id,
            )
        )
    return customers
