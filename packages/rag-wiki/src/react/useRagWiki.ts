import { useState, useCallback } from "react";
import { RagWikiClient } from "../client";
import type { QueryResult, RagWikiConfig } from "../types";

export function useRagWiki(config: RagWikiConfig) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<QueryResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const client = new RagWikiClient(config);

  const query = useCallback(
    async (question: string) => {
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

  const writeback = useCallback(
    async (question: string, answer: string) => {
      await client.writeback({ question, answer, source: "human" });
      setResult(null);
    },
    [config.apiUrl, config.subdomain]
  );

  return { query, writeback, result, loading, error };
}
