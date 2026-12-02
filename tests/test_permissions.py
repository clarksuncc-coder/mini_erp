def login(client, username: str, password: str) -> str:
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "access_token" in data
    return data["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_four_users_can_login(client):
    for username, password in (
        ("admin", "admin123"),
        ("sales1", "sales123"),
        ("sales2", "sales123"),
        ("finance", "fin123"),
    ):
        token = login(client, username, password)
        me = client.get("/me", headers=auth_header(token))
        assert me.status_code == 200
        assert me.json()["username"] == username


def test_sales1_customers_exclude_other_org(client):
    token = login(client, "sales1", "sales123")
    resp = client.get("/customers", headers=auth_header(token))
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total"] == 5
    names = [item["name"] for item in payload["items"]]
    assert all("华东" in name for name in names)
    assert all("华南" not in name for name in names)

    codes = {item["code"] for item in payload["items"]}
    assert all(code.startswith("C-E-") for code in codes)


def test_sales1_and_sales2_customer_sets_disjoint(client):
    t1 = login(client, "sales1", "sales123")
    t2 = login(client, "sales2", "sales123")
    c1 = {item["id"] for item in client.get("/customers", headers=auth_header(t1)).json()["items"]}
    c2 = {item["id"] for item in client.get("/customers", headers=auth_header(t2)).json()["items"]}
    assert c1 and c2
    assert c1.isdisjoint(c2)


def test_sales1_forbidden_on_other_org_customer(client):
    sales1 = login(client, "sales1", "sales123")
    sales2 = login(client, "sales2", "sales123")
    other = client.get("/customers", headers=auth_header(sales2)).json()["items"][0]
    resp = client.get(f"/customers/{other['id']}", headers=auth_header(sales1))
    assert resp.status_code == 403
    body = resp.json()
    assert body["error"] == "FORBIDDEN"


def test_sales1_forbidden_on_other_org_order(client):
    sales1 = login(client, "sales1", "sales123")
    sales2 = login(client, "sales2", "sales123")
    other_order = client.get("/orders", headers=auth_header(sales2)).json()["items"][0]
    resp = client.get(f"/orders/{other_order['id']}", headers=auth_header(sales1))
    assert resp.status_code == 403
    assert resp.json()["error"] == "FORBIDDEN"


def test_admin_sees_all(client):
    token = login(client, "admin", "admin123")
    customers = client.get("/customers", headers=auth_header(token)).json()
    orders = client.get("/orders", headers=auth_header(token)).json()
    assert customers["total"] == 10
    assert orders["total"] == 24


def test_finance_masks_sensitive_customer_fields(client):
    token = login(client, "finance", "fin123")
    item = client.get("/customers", headers=auth_header(token)).json()["items"][0]
    assert "***" in item["contact_email"] or item["contact_email"].endswith("@e.example.com")
    assert "****" in item["contact_phone"]
    assert item["address"] == "***"


def test_sales_cannot_create_order_outside_scope(client):
    sales1 = login(client, "sales1", "sales123")
    sales2 = login(client, "sales2", "sales123")
    other = client.get("/customers", headers=auth_header(sales2)).json()["items"][0]
    resp = client.post(
        "/orders",
        headers=auth_header(sales1),
        json={"customer_id": other["id"], "amount": 99.0},
    )
    assert resp.status_code == 403
    assert resp.json()["error"] == "FORBIDDEN"


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"
