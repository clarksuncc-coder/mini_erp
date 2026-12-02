from __future__ import annotations

from datetime import datetime
from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["admin", "sales", "finance"]
ScopeType = Literal["all", "org", "self"]
OrderStatus = Literal["draft", "submitted", "approved"]

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class LoginRequest(BaseModel):
    username: str
    password: str


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str
    role: Role
    scope_type: ScopeType
    org_id: Optional[int] = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserBrief


class MeResponse(BaseModel):
    id: int
    username: str
    name: str
    role: Role
    scope_type: ScopeType
    org_id: Optional[int] = None


class DataScopeResponse(BaseModel):
    scope_type: ScopeType
    org_id: Optional[int] = None
    org_name: Optional[str] = None
    salesperson_id: Optional[int] = None
    role: Role


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    contact_name: str
    contact_phone: str
    contact_email: str
    address: str
    org_id: int
    org_name: Optional[str] = None
    salesperson_id: int
    salesperson_name: Optional[str] = None
    created_at: Optional[datetime] = None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_no: str
    customer_id: int
    customer_name: Optional[str] = None
    salesperson_id: int
    salesperson_name: Optional[str] = None
    org_id: int
    org_name: Optional[str] = None
    status: OrderStatus
    amount: float
    currency: str
    remark: Optional[str] = None
    created_at: Optional[datetime] = None


class OrderCreate(BaseModel):
    customer_id: int
    amount: float = Field(gt=0)
    status: OrderStatus = "draft"
    currency: str = "CNY"
    remark: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    service: str = "mini-erp"


class FieldMeta(BaseModel):
    name: str
    type: str
    description: str
    sensitive: bool = False


class ResourceMeta(BaseModel):
    name: str
    path: str
    description: str
    fields: list[FieldMeta]


class MetaResourcesResponse(BaseModel):
    resources: list[ResourceMeta]
