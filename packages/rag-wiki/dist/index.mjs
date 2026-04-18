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
export {
  RagWikiClient
};
