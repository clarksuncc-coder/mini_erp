# Mini ERP（权限沙箱）

独立 FastAPI 后端，供「个人 Agent 客户端」对接。重点不是完整 ERP，而是：

- 可登录（JWT）
- 角色 + 数据范围
- 模拟客户 / 订单
- **服务端强制按当前用户过滤**，客户端无法传参升权

默认地址：`http://127.0.0.1:8787`  
前端控制台：`http://127.0.0.1:8787/ui/`（登录、客户、订单）  
Swagger：`http://127.0.0.1:8787/docs`  
OpenAPI JSON：`http://127.0.0.1:8787/openapi.json`

## 10 分钟启动

```bash
cd mini_erp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.main
```

健康检查：

```bash
curl -s http://127.0.0.1:8787/health
```

## 开发账号（仅本地）

| 用户名 | 密码 | 角色 | 数据范围 |
|--------|------|------|----------|
| admin | admin123 | admin | 全部 |
| sales1 | sales123 | sales | 华东销售 |
| sales2 | sales123 | sales | 华南销售 |
| finance | fin123 | finance | 全部（客户敏感字段脱敏） |

## 权限模型

1. `POST /auth/login` 换取 `access_token`
2. 请求头：`Authorization: Bearer <token>`
3. 列表 / 详情由服务端按 `scope_type`（`all|org|self`）过滤
4. 客户端传入的 `orgId` / `salespersonId` **会被忽略**，不能升权
5. 越权访问返回 `403`：

```json
{ "error": "FORBIDDEN", "message": "..." }
```

## curl 验证：三人数据范围差异

### 1) sales1 只看华东

```bash
TOKEN_S1=$(curl -s -X POST http://127.0.0.1:8787/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"sales1","password":"sales123"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

echo "=== sales1 data-scope ==="
curl -s http://127.0.0.1:8787/me/data-scope -H "Authorization: Bearer $TOKEN_S1" | python3 -m json.tool

echo "=== sales1 customers (expect 华东 only) ==="
curl -s 'http://127.0.0.1:8787/customers?page_size=50' -H "Authorization: Bearer $TOKEN_S1" \
  | python3 -c 'import sys,json; d=json.load(sys.stdin); print("total=",d["total"]); print([i["name"] for i in d["items"]])'
```

### 2) sales2 只看华南（与 sales1 互斥）

```bash
TOKEN_S2=$(curl -s -X POST http://127.0.0.1:8787/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"sales2","password":"sales123"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

echo "=== sales2 customers (expect 华南 only) ==="
curl -s 'http://127.0.0.1:8787/customers?page_size=50' -H "Authorization: Bearer $TOKEN_S2" \
  | python3 -c 'import sys,json; d=json.load(sys.stdin); print("total=",d["total"]); print([i["name"] for i in d["items"]])'
```

### 3) admin 看全部

```bash
TOKEN_ADMIN=$(curl -s -X POST http://127.0.0.1:8787/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

echo "=== admin customers/orders total ==="
curl -s 'http://127.0.0.1:8787/customers?page_size=50' -H "Authorization: Bearer $TOKEN_ADMIN" \
  | python3 -c 'import sys,json; print("customers.total=",json.load(sys.stdin)["total"])'
curl -s 'http://127.0.0.1:8787/orders?page_size=50' -H "Authorization: Bearer $TOKEN_ADMIN" \
  | python3 -c 'import sys,json; print("orders.total=",json.load(sys.stdin)["total"])'
```

### 4) 越权访问 → 403

```bash
# 取华南某个客户 id，用 sales1 的 token 访问
OTHER_ID=$(curl -s 'http://127.0.0.1:8787/customers?page_size=1' -H "Authorization: Bearer $TOKEN_S2" \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["items"][0]["id"])')

curl -s -i "http://127.0.0.1:8787/customers/$OTHER_ID" -H "Authorization: Bearer $TOKEN_S1" | head -n 20
```

期望：`HTTP/1.1 403`，body 含 `"error":"FORBIDDEN"`。

## 必备 API

| Method | Path | 说明 |
|--------|------|------|
| POST | `/auth/login` | 登录 |
| GET | `/me` | 当前用户 |
| GET | `/me/data-scope` | 数据范围 |
| GET | `/customers` | 客户分页列表 |
| GET | `/customers/{id}` | 客户详情（越权 403） |
| GET | `/orders` | 订单分页；`?customerId=&status=` |
| GET | `/orders/{id}` | 订单详情（越权 403） |
| POST | `/orders` | 创建订单（sales 仅本范围客户） |
| GET | `/health` | 健康检查 |
| GET | `/meta/resources` | Agent 资源/字段元数据 |
| GET | `/openapi.json` | OpenAPI |

## 测试

```bash
source .venv/bin/activate
pytest -q
```

关键断言：`sales1` 客户不含华南；访问其他部门客户/订单 id → `403`。

## 目录结构

```
app/
  auth/       # 登录 + JWT
  rbac/       # 数据范围强制过滤
  customers/  # 客户 API
  orders/     # 订单 API
  meta/       # Agent 元数据
  seed.py     # 启动种子数据
tests/
  test_permissions.py
```

## 明确不做

- 金蝶 / 云之家组织同步
- 复杂审批流、总账、库存
- 多租户 SaaS 计费
- Agent 客户端 UI 融合（本仓库只提供 API）
