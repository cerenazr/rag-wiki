import * as react_jsx_runtime from 'react/jsx-runtime';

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

interface Props extends RagWikiConfig {
    placeholder?: string;
    theme?: "light" | "dark";
    position?: "bottom-right" | "bottom-left";
}
declare function RagWikiWidget({ apiUrl, subdomain, placeholder, theme, position, }: Props): react_jsx_runtime.JSX.Element;

declare function useRagWiki(config: RagWikiConfig): {
    query: (question: string) => Promise<QueryResult | null>;
    writeback: (question: string, answer: string) => Promise<void>;
    result: QueryResult | null;
    loading: boolean;
    error: string | null;
};

export { RagWikiWidget, useRagWiki };
