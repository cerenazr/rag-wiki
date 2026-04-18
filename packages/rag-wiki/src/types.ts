export interface RagWikiConfig {
  apiUrl: string;
  subdomain: string;
}

export interface QueryResult {
  answer: string | null;
  sources: string[];
  confidence: number;
  escalation: string | null;
  reason: string | null;
}

export interface WikiPage {
  slug: string;
  title: string;
  page_type: string;
  status: "confirmed" | "candidate";
  confidence: string;
  has_conflicts: boolean;
  body: string;
}

export interface CandidatePage {
  slug: string;
  title: string;
  confidence: string;
  warnings: string[];
  body: string;
}

export interface WritebackRequest {
  question: string;
  answer: string;
  source?: "human" | "system";
  confidence?: number;
}

export interface IngestResponse {
  subdomain: string;
  pages_written: number;
  conflicts: number;
}
