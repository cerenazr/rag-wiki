"use strict";
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

// src/react/index.tsx
var react_exports = {};
__export(react_exports, {
  RagWikiWidget: () => RagWikiWidget,
  useRagWiki: () => useRagWiki
});
module.exports = __toCommonJS(react_exports);

// src/react/RagWikiWidget.tsx
var import_react2 = require("react");

// src/react/useRagWiki.ts
var import_react = require("react");

// src/client.ts
var RagWikiClient = class {
  constructor(config) {
    this.baseUrl = config.apiUrl.replace(/\/$/, "");
    this.subdomain = config.subdomain;
  }
  async fetch(path, init) {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { "Content-Type": "application/json", ...init?.headers },
      ...init
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail ?? res.statusText);
    }
    return res.json();
  }
  async query(question) {
    return this.fetch("/query", {
      method: "POST",
      body: JSON.stringify({ question, subdomain: this.subdomain })
    });
  }
  async getSubdomains() {
    const data = await this.fetch("/subdomains");
    return data.subdomains;
  }
  async getWiki() {
    return this.fetch(`/wiki/${this.subdomain}`);
  }
  async getPage(slug) {
    return this.fetch(`/wiki/${this.subdomain}/${slug}`);
  }
  async writeback(req) {
    return this.fetch("/writeback", {
      method: "POST",
      body: JSON.stringify({ ...req, subdomain: this.subdomain })
    });
  }
  async getCandidates() {
    return this.fetch(`/lint/${this.subdomain}`);
  }
  async approveCandidate(slug) {
    await this.fetch(`/lint/${this.subdomain}/${slug}/approve`, { method: "POST" });
  }
  async rejectCandidate(slug) {
    await this.fetch(`/lint/${this.subdomain}/${slug}`, { method: "DELETE" });
  }
  async ingest(file) {
    const form = new FormData();
    form.append("subdomain", this.subdomain);
    form.append("file", file);
    const res = await fetch(`${this.baseUrl}/ingest`, { method: "POST", body: form });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }
};

// src/react/useRagWiki.ts
function useRagWiki(config) {
  const [loading, setLoading] = (0, import_react.useState)(false);
  const [result, setResult] = (0, import_react.useState)(null);
  const [error, setError] = (0, import_react.useState)(null);
  const client = new RagWikiClient(config);
  const query = (0, import_react.useCallback)(
    async (question) => {
      setLoading(true);
      setError(null);
      setResult(null);
      try {
        const r = await client.query(question);
        setResult(r);
        return r;
      } catch (e) {
        const msg = e instanceof Error ? e.message : "Unknown error";
        setError(msg);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [config.apiUrl, config.subdomain]
  );
  const writeback = (0, import_react.useCallback)(
    async (question, answer) => {
      await client.writeback({ question, answer, source: "human" });
      setResult(null);
    },
    [config.apiUrl, config.subdomain]
  );
  return { query, writeback, result, loading, error };
}

// src/react/RagWikiWidget.tsx
var import_jsx_runtime = require("react/jsx-runtime");
var S = {
  fab: (open, pos) => ({
    position: "fixed",
    bottom: 24,
    ...pos === "bottom-right" ? { right: 24 } : { left: 24 },
    width: 52,
    height: 52,
    borderRadius: "50%",
    background: "#2563eb",
    color: "#fff",
    border: "none",
    cursor: "pointer",
    fontSize: 22,
    boxShadow: "0 4px 16px rgba(0,0,0,0.18)",
    zIndex: 9999,
    display: open ? "none" : "flex",
    alignItems: "center",
    justifyContent: "center"
  }),
  panel: (pos, dark) => ({
    position: "fixed",
    bottom: 24,
    ...pos === "bottom-right" ? { right: 24 } : { left: 24 },
    width: 360,
    maxHeight: 540,
    background: dark ? "#1e1e2e" : "#fff",
    color: dark ? "#cdd6f4" : "#1e293b",
    borderRadius: 16,
    boxShadow: "0 8px 32px rgba(0,0,0,0.22)",
    display: "flex",
    flexDirection: "column",
    zIndex: 9999,
    overflow: "hidden",
    fontFamily: "system-ui, sans-serif",
    fontSize: 14
  }),
  header: (dark) => ({
    background: "#2563eb",
    color: "#fff",
    padding: "12px 16px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    fontWeight: 600,
    fontSize: 15
  }),
  body: () => ({
    flex: 1,
    overflowY: "auto",
    padding: 16,
    display: "flex",
    flexDirection: "column",
    gap: 12
  }),
  input: (dark) => ({
    border: `1px solid ${dark ? "#45475a" : "#e2e8f0"}`,
    borderRadius: 8,
    padding: "8px 12px",
    fontSize: 14,
    background: dark ? "#313244" : "#f8fafc",
    color: dark ? "#cdd6f4" : "#1e293b",
    outline: "none",
    width: "100%",
    boxSizing: "border-box"
  }),
  btn: (primary) => ({
    padding: "8px 16px",
    borderRadius: 8,
    border: "none",
    cursor: "pointer",
    fontWeight: 600,
    fontSize: 13,
    background: primary ? "#2563eb" : "#e2e8f0",
    color: primary ? "#fff" : "#1e293b"
  }),
  badge: (type) => ({
    display: "inline-block",
    padding: "2px 8px",
    borderRadius: 99,
    fontSize: 11,
    fontWeight: 700,
    background: type === "ok" ? "#dcfce7" : "#fef3c7",
    color: type === "ok" ? "#166534" : "#92400e",
    marginBottom: 4
  })
};
function RagWikiWidget({
  apiUrl,
  subdomain,
  placeholder = "Bir soru sorun\u2026",
  theme = "light",
  position = "bottom-right"
}) {
  const [open, setOpen] = (0, import_react2.useState)(false);
  const [input, setInput] = (0, import_react2.useState)("");
  const [lastQ, setLastQ] = (0, import_react2.useState)("");
  const [writebackText, setWritebackText] = (0, import_react2.useState)("");
  const [wbSent, setWbSent] = (0, import_react2.useState)(false);
  const dark = theme === "dark";
  const { query, writeback, result, loading, error } = useRagWiki({ apiUrl, subdomain });
  const handleQuery = async () => {
    if (!input.trim()) return;
    setLastQ(input);
    setWritebackText("");
    setWbSent(false);
    await query(input.trim());
    setInput("");
  };
  const handleWriteback = async () => {
    if (!writebackText.trim()) return;
    await writeback(lastQ, writebackText.trim());
    setWbSent(true);
  };
  return /* @__PURE__ */ (0, import_jsx_runtime.jsxs)(import_jsx_runtime.Fragment, { children: [
    /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", { style: S.fab(open, position), onClick: () => setOpen(true), children: "\u{1F4AC}" }),
    open && /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { style: S.panel(position, dark), children: [
      /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { style: S.header(dark), children: [
        /* @__PURE__ */ (0, import_jsx_runtime.jsx)("span", { children: "\u{1F4D6} rag-wiki" }),
        /* @__PURE__ */ (0, import_jsx_runtime.jsx)(
          "button",
          {
            onClick: () => setOpen(false),
            style: { background: "none", border: "none", color: "#fff", cursor: "pointer", fontSize: 18 },
            children: "\xD7"
          }
        )
      ] }),
      /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { style: S.body(), children: [
        /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { style: { display: "flex", gap: 8 }, children: [
          /* @__PURE__ */ (0, import_jsx_runtime.jsx)(
            "input",
            {
              style: S.input(dark),
              value: input,
              onChange: (e) => setInput(e.target.value),
              onKeyDown: (e) => e.key === "Enter" && handleQuery(),
              placeholder,
              disabled: loading
            }
          ),
          /* @__PURE__ */ (0, import_jsx_runtime.jsx)("button", { style: S.btn(true), onClick: handleQuery, disabled: loading, children: loading ? "\u2026" : "Sor" })
        ] }),
        error && /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { color: "#ef4444", fontSize: 13 }, children: error }),
        result?.answer && /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
          /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("span", { style: S.badge("ok"), children: [
            "\u2713 ",
            (result.confidence * 100).toFixed(0),
            "%"
          ] }),
          /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { lineHeight: 1.6, whiteSpace: "pre-wrap" }, children: result.answer }),
          result.sources.length > 0 && /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { marginTop: 8, fontSize: 12, opacity: 0.6 }, children: result.sources.map((s) => /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("span", { style: { marginRight: 6 }, children: [
            "[",
            s,
            "]"
          ] }, s)) })
        ] }),
        result && !result.answer && /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("div", { children: [
          /* @__PURE__ */ (0, import_jsx_runtime.jsxs)("span", { style: S.badge("esc"), children: [
            "\u26A0 ",
            result.escalation
          ] }),
          /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { fontSize: 13, marginBottom: 8 }, children: result.reason }),
          !wbSent ? /* @__PURE__ */ (0, import_jsx_runtime.jsxs)(import_jsx_runtime.Fragment, { children: [
            /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { fontSize: 12, opacity: 0.7, marginBottom: 4 }, children: "Cevab\u0131 biliyor musunuz? Yaz\u0131n, wiki'ye eklensin:" }),
            /* @__PURE__ */ (0, import_jsx_runtime.jsx)(
              "textarea",
              {
                style: { ...S.input(dark), height: 72, resize: "none" },
                value: writebackText,
                onChange: (e) => setWritebackText(e.target.value),
                placeholder: "Do\u011Fru cevab\u0131 yaz\u0131n\u2026"
              }
            ),
            /* @__PURE__ */ (0, import_jsx_runtime.jsx)(
              "button",
              {
                style: { ...S.btn(true), marginTop: 6, width: "100%" },
                onClick: handleWriteback,
                disabled: !writebackText.trim(),
                children: "Wiki'ye Kaydet"
              }
            )
          ] }) : /* @__PURE__ */ (0, import_jsx_runtime.jsx)("div", { style: { color: "#16a34a", fontSize: 13 }, children: "\u2713 Te\u015Fekk\xFCrler, kaydedildi." })
        ] })
      ] })
    ] })
  ] });
}
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  RagWikiWidget,
  useRagWiki
});
