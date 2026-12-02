(() => {
  const TOKEN_KEY = "mini_erp_token";
  const USER_KEY = "mini_erp_user";

  const $ = (id) => document.getElementById(id);

  const state = {
    token: localStorage.getItem(TOKEN_KEY) || "",
    user: JSON.parse(localStorage.getItem(USER_KEY) || "null"),
    tab: "overview",
  };

  function saveSession(token, user) {
    state.token = token;
    state.user = user;
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    state.token = "";
    state.user = null;
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  async function api(path, options = {}) {
    const headers = Object.assign(
      { "Content-Type": "application/json" },
      options.headers || {}
    );
    if (state.token) {
      headers.Authorization = `Bearer ${state.token}`;
    }
    const resp = await fetch(path, { ...options, headers });
    let body = null;
    const text = await resp.text();
    if (text) {
      try {
        body = JSON.parse(text);
      } catch (_) {
        body = { message: text };
      }
    }
    if (!resp.ok) {
      const msg =
        (body && (body.message || body.detail?.message || body.detail)) ||
        `HTTP ${resp.status}`;
      const err = new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
      err.status = resp.status;
      err.body = body;
      throw err;
    }
    return body;
  }

  function showLogin() {
    $("view-login").classList.remove("hidden");
    $("view-app").classList.add("hidden");
  }

  function showApp() {
    $("view-login").classList.add("hidden");
    $("view-app").classList.remove("hidden");
    const u = state.user || {};
    $("user-chip").textContent = `${u.display_name || u.username || "用户"} · ${u.role || ""}`;
    $("api-base").textContent = window.location.origin;
    switchTab(state.tab);
  }

  function switchTab(tab) {
    state.tab = tab;
    document.querySelectorAll("#nav-tabs button").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tab);
    });
    ["overview", "customers", "orders"].forEach((name) => {
      $(`tab-${name}`).classList.toggle("hidden", name !== tab);
    });
    if (tab === "overview") loadOverview();
    if (tab === "customers") loadCustomers();
    if (tab === "orders") loadOrders();
  }

  async function loadOverview() {
    try {
      const [me, scope] = await Promise.all([
        api("/me"),
        api("/me/data-scope"),
      ]);
      $("me-json").textContent = JSON.stringify(me, null, 2);
      $("scope-json").textContent = JSON.stringify(scope, null, 2);
    } catch (err) {
      if (err.status === 401) return logout();
      $("me-json").textContent = err.message;
      $("scope-json").textContent = "";
    }
  }

  async function loadCustomers() {
    try {
      const data = await api("/customers?page_size=100");
      $("customers-summary").textContent = `共 ${data.total} 条（已按当前用户范围过滤）`;
      const tbody = $("customers-body");
      tbody.innerHTML = "";
      data.items.forEach((c) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${c.id}</td>
          <td>${escapeHtml(c.code)}</td>
          <td>${escapeHtml(c.name)}</td>
          <td>${escapeHtml(c.contact_name)}</td>
          <td>${escapeHtml(c.contact_phone)}</td>
          <td>${escapeHtml(c.org_name || "-")}</td>
          <td><button type="button" class="btn linkish" data-cid="${c.id}">详情</button></td>
        `;
        tbody.appendChild(tr);
      });
      tbody.querySelectorAll("[data-cid]").forEach((btn) => {
        btn.addEventListener("click", () => showCustomerDetail(Number(btn.dataset.cid)));
      });
    } catch (err) {
      if (err.status === 401) return logout();
      $("customers-summary").textContent = err.message;
      $("customers-body").innerHTML = "";
    }
  }

  async function showCustomerDetail(id) {
    try {
      const c = await api(`/customers/${id}`);
      $("customer-detail").classList.remove("hidden");
      $("customer-detail-json").textContent = JSON.stringify(c, null, 2);
    } catch (err) {
      $("customer-detail").classList.remove("hidden");
      $("customer-detail-json").textContent = JSON.stringify(
        err.body || { error: "ERROR", message: err.message },
        null,
        2
      );
    }
  }

  async function loadOrders() {
    try {
      const params = new URLSearchParams({ page_size: "100" });
      const status = $("filter-status").value;
      const customerId = $("filter-customer").value;
      if (status) params.set("status", status);
      if (customerId) params.set("customerId", customerId);
      const data = await api(`/orders?${params.toString()}`);
      $("orders-summary").textContent = `共 ${data.total} 条`;
      const tbody = $("orders-body");
      tbody.innerHTML = "";
      data.items.forEach((o) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${o.id}</td>
          <td>${escapeHtml(o.order_no)}</td>
          <td>${escapeHtml(o.customer_name || String(o.customer_id))}</td>
          <td>${escapeHtml(o.status)}</td>
          <td>${Number(o.amount).toLocaleString("zh-CN", { minimumFractionDigits: 2 })} ${o.currency}</td>
          <td>${escapeHtml(o.org_name || "-")}</td>
          <td><button type="button" class="btn linkish" data-oid="${o.id}">详情</button></td>
        `;
        tbody.appendChild(tr);
      });
      tbody.querySelectorAll("[data-oid]").forEach((btn) => {
        btn.addEventListener("click", () => showOrderDetail(Number(btn.dataset.oid)));
      });
    } catch (err) {
      if (err.status === 401) return logout();
      $("orders-summary").textContent = err.message;
      $("orders-body").innerHTML = "";
    }
  }

  async function showOrderDetail(id) {
    try {
      const o = await api(`/orders/${id}`);
      $("order-detail").classList.remove("hidden");
      $("order-detail-json").textContent = JSON.stringify(o, null, 2);
    } catch (err) {
      $("order-detail").classList.remove("hidden");
      $("order-detail-json").textContent = JSON.stringify(
        err.body || { error: "ERROR", message: err.message },
        null,
        2
      );
    }
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  async function login(username, password) {
    $("login-error").textContent = "";
    const data = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    saveSession(data.access_token, data.user);
    showApp();
  }

  function logout() {
    clearSession();
    showLogin();
  }

  function bindEvents() {
    $("login-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await login($("username").value.trim(), $("password").value);
      } catch (err) {
        $("login-error").textContent = err.message || "登录失败";
      }
    });

    document.querySelectorAll(".quick-accounts button").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("username").value = btn.dataset.user;
        $("password").value = btn.dataset.pass;
      });
    });

    $("btn-logout").addEventListener("click", logout);

    document.querySelectorAll("#nav-tabs button").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    $("btn-refresh-customers").addEventListener("click", loadCustomers);
    $("btn-refresh-orders").addEventListener("click", loadOrders);

    $("btn-show-create").addEventListener("click", () => {
      $("create-order").classList.toggle("hidden");
      $("create-order-msg").textContent = "";
    });

    $("create-order-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      $("create-order-msg").textContent = "提交中…";
      try {
        const created = await api("/orders", {
          method: "POST",
          body: JSON.stringify({
            customer_id: Number($("new-customer-id").value),
            amount: Number($("new-amount").value),
            status: $("new-status").value,
          }),
        });
        $("create-order-msg").textContent = `已创建订单 ${created.order_no}`;
        $("create-order").classList.add("hidden");
        await loadOrders();
        await showOrderDetail(created.id);
      } catch (err) {
        $("create-order-msg").textContent = err.message;
      }
    });
  }

  async function boot() {
    bindEvents();
    if (!state.token) {
      showLogin();
      return;
    }
    try {
      const me = await api("/me");
      // keep display fields aligned with login payload
      state.user = {
        ...(state.user || {}),
        id: me.id,
        username: me.username,
        display_name: me.name,
        role: me.role,
        scope_type: me.scope_type,
        org_id: me.org_id,
      };
      localStorage.setItem(USER_KEY, JSON.stringify(state.user));
      showApp();
    } catch (_) {
      logout();
    }
  }

  boot();
})();
