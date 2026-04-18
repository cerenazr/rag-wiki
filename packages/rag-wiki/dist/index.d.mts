interface RagWikiConfig {
    apiUrl: string;
    subdomain: string;
}
interface QueryResult {
    answer: string | null;
    sources: string[];
    confidence: number;
    escalation: string | null;
    reason: string | null;
}
interface WikiPage {
    slug: string;
    title: string;
    page_type: string;
    status: "confirmed" | "candidate";
    confidence: string;
    has_conflicts: boolean;
    body: string;
}
interface CandidatePage {
    slug: string;
    title: string;
    confidence: string;
    warnings: string[];
    body: string;
}
interface WritebackRequest {
    question: string;
    answer: string;
    source?: "human" | "system";
    confidence?: number;
}
interface IngestResponse {
    subdomain: string;
    pages_written: number;
    conflicts: number;
}

declare class RagWikiClient {
    private baseUrl;
    private subdomain;
    constructor(config: RagWikiConfig);
    private fetch;
    query(question: string): Promise<QueryResult>;
    getSubdomains(): Promise<string[]>;
    getWiki(): Promise<WikiPage[]>;
    getPage(slug: string): Promise<WikiPage>;
    writeback(req: WritebackRequest): Promise<{
        slug: string;
        status: string;
    }>;
    getCandidates(): Promise<CandidatePage[]>;
    approveCandidate(slug: string): Promise<void>;
    rejectCandidate(slug: string): Promise<void>;
    ingest(file: File): Promise<IngestResponse>;
}

export { type CandidatePage, type IngestResponse, type QueryResult, RagWikiClient, type RagWikiConfig, type WikiPage, type WritebackRequest };
