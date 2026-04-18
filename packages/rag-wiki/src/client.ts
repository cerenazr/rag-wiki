import type {
  RagWikiConfig,
  QueryResult,
  WikiPage,
  CandidatePage,
  WritebackRequest,
  IngestResponse,
} from "./types";

export class RagWikiClient {
  private baseUrl: string;
  private subdomain: string;

  constructor(config: RagWikiConfig) {
    this.baseUrl = config.apiUrl.replace(/\/$/, "");
    this.subdomain = config.subdomain;
  }

  private async fetch<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { "Content-Type": "application/json", ...init?.headers },
      ...init,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail ?? res.statusText);
    }
    return res.json();
  }

  async query(question: string): Promise<QueryResult> {
    return this.fetch("/query", {
      method: "POST",
      body: JSON.stringify({ question, subdomain: this.subdomain }),
    });
  }

  async getSubdomains(): Promise<string[]> {
    const data = await this.fetch<{ subdomains: string[] }>("/subdomains");
    return data.subdomains;
  }

  async getWiki(): Promise<WikiPage[]> {
    return this.fetch(`/wiki/${this.subdomain}`);
  }

  async getPage(slug: string): Promise<WikiPage> {
    return this.fetch(`/wiki/${this.subdomain}/${slug}`);
  }

  async writeback(req: WritebackRequest): Promise<{ slug: string; status: string }> {
    return this.fetch("/writeback", {
      method: "POST",
      body: JSON.stringify({ ...req, subdomain: this.subdomain }),
    });
  }

  async getCandidates(): Promise<CandidatePage[]> {
    return this.fetch(`/lint/${this.subdomain}`);
  }

  async approveCandidate(slug: string): Promise<void> {
    await this.fetch(`/lint/${this.subdomain}/${slug}/approve`, { method: "POST" });
  }

  async rejectCandidate(slug: string): Promise<void> {
    await this.fetch(`/lint/${this.subdomain}/${slug}`, { method: "DELETE" });
  }

  async ingest(file: File): Promise<IngestResponse> {
    const form = new FormData();
    form.append("subdomain", this.subdomain);
    form.append("file", file);
    const res = await fetch(`${this.baseUrl}/ingest`, { method: "POST", body: form });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }
}
