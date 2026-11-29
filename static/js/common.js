async function api(path, opts = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = { 原始: text }; }
  if (!res.ok) {
    const err = new Error((data && data.错误) || res.statusText || "请求失败");
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

async function ensureAuth() {
  try {
    await api("/api/我");
  } catch (e) {
    if (e.status === 401) location.href = "/login";
    throw e;
  }
}

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => {
    if (k === "className") node.className = v;
    else if (k === "text") node.textContent = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
    else node.setAttribute(k, v);
  });
  (Array.isArray(children) ? children : [children]).forEach((c) => {
    if (c == null) return;
    node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  });
  return node;
}

function chip(状态) {
  const c = el("span", { className: "chip", text: 状态 });
  const s = String(状态);
  if (["已出", "合格", "启用", "待装", "绿"].includes(s)) c.classList.add("ok");
  if (["在窑", "待检", "待处置", "琥珀"].includes(s)) c.classList.add("warn");
  if (["旁路", "停用", "拒", "红", "不合格", "阻断"].some((x) => s.includes(x))) c.classList.add("bad");
  return c;
}

function blockCard(行) {
  const card = el("div", { className: "card block" });
  card.append(
    el("h3", { text: `窑位 ${行.窑位} · 贯验不合格，阻断再装` }),
    el("div", { className: "kv" }, [
      el("span", { text: `贯验 ${行.贯验编号}` }),
      el("span", { text: `匣号 ${行.匣号 || "未入匣"}` }),
      el("span", { text: `硬度 ${行.硬度}／色差 ${行.色差}` }),
    ]),
    el("p", { className: "blockmsg", text: 行.阻断中文 }),
  );
  return card;
}

function table(headers, rows) {
  const t = el("table", { className: "table" });
  const thead = el("thead");
  thead.appendChild(el("tr", {}, headers.map((h) => el("th", { text: h }))));
  const tbody = el("tbody");
  rows.forEach((cols) => {
    tbody.appendChild(el("tr", {}, cols.map((c) => el("td", {}, [c]))));
  });
  t.append(thead, tbody);
  return t;
}

document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("btnLogout");
  if (btn) {
    btn.addEventListener("click", async () => {
      await api("/api/注销", { method: "POST", body: "{}" });
      location.href = "/login";
    });
  }
});


window.KILN_PAGE_KEYS = ["overview","batches","curves","loads","bypass","checks","rules","fixtures"];
window.kilnPagePath = (key) => `/static/js/pages/${key}.js`;
