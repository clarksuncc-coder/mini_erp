from fastapi import APIRouter, Depends

from app.deps import get_current_user
from app.models import User
from app.schemas import FieldMeta, MetaResourcesResponse, ResourceMeta

router = APIRouter(tags=["meta"])


@router.get("/meta/resources", response_model=MetaResourcesResponse)
def meta_resources(_: User = Depends(get_current_user)) -> MetaResourcesResponse:
    return MetaResourcesResponse(
        resources=[
            ResourceMeta(
                name="customers",
                path="/customers",
                description="CRM customers filtered by current user data scope",
                fields=[
                    FieldMeta(name="id", type="int", description="Customer id"),
                    FieldMeta(name="code", type="string", description="Customer code"),
                    FieldMeta(name="name", type="string", description="Customer name"),
                    FieldMeta(
                        name="contact_phone",
                        type="string",
                        description="Contact phone (masked for finance)",
                        sensitive=True,
                    ),
                    FieldMeta(
                        name="contact_email",
                        type="string",
                        description="Contact email (masked for finance)",
                        sensitive=True,
                    ),
                    FieldMeta(
                        name="address",
                        type="string",
                        description="Address (masked for finance)",
                        sensitive=True,
                    ),
                    FieldMeta(name="org_id", type="int", description="Owning organization id"),
                    FieldMeta(name="salesperson_id", type="int", description="Owning salesperson id"),
                ],
            ),
            ResourceMeta(
                name="orders",
                path="/orders",
                description="Sales orders filtered by current user data scope",
                fields=[
                    FieldMeta(name="id", type="int", description="Order id"),
                    FieldMeta(name="order_no", type="string", description="Order number"),
                    FieldMeta(name="customer_id", type="int", description="Customer id"),
                    FieldMeta(name="status", type="string", description="draft|submitted|approved"),
                    FieldMeta(name="amount", type="float", description="Order amount"),
                    FieldMeta(name="currency", type="string", description="Currency code"),
                    FieldMeta(name="org_id", type="int", description="Owning organization id"),
                    FieldMeta(name="salesperson_id", type="int", description="Owning salesperson id"),
                ],
            ),
            ResourceMeta(
                name="me",
                path="/me",
                description="Current authenticated user profile",
                fields=[
                    FieldMeta(name="id", type="int", description="User id"),
                    FieldMeta(name="name", type="string", description="Display name"),
                    FieldMeta(name="role", type="string", description="admin|sales|finance"),
                ],
            ),
            ResourceMeta(
                name="data-scope",
                path="/me/data-scope",
                description="Effective data scope for the current user",
                fields=[
                    FieldMeta(name="scope_type", type="string", description="all|org|self"),
                    FieldMeta(name="org_id", type="int", description="Organization id if scoped"),
                    FieldMeta(name="org_name", type="string", description="Organization name"),
                    FieldMeta(name="salesperson_id", type="int", description="Salesperson id for sales"),
                ],
            ),
        ]
    )
