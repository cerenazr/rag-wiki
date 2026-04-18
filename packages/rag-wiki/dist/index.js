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

// src/index.ts
var src_exports = {};
__export(src_exports, {
  RagWikiClient: () => RagWikiClient
});
module.exports = __toCommonJS(src_exports);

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
// Annotate the CommonJS export names for ESM import in node:
0 && (module.exports = {
  RagWikiClient
});
