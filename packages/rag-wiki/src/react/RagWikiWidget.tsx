import { useState, useRef } from "react";
import type { RagWikiConfig } from "../types";
import { useRagWiki } from "./useRagWiki";

interface Props extends RagWikiConfig {
  placeholder?: string;
  theme?: "light" | "dark";
  position?: "bottom-right" | "bottom-left";
}

const S = {
  fab: (open: boolean, pos: string): React.CSSProperties => ({
    position: "fixed",
    bottom: 24,
    ...(pos === "bottom-right" ? { right: 24 } : { left: 24 }),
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
    justifyContent: "center",
  }),
  panel: (pos: string, dark: boolean): React.CSSProperties => ({
    position: "fixed",
    bottom: 24,
    ...(pos === "bottom-right" ? { right: 24 } : { left: 24 }),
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
    fontSize: 14,
  }),
  header: (dark: boolean): React.CSSProperties => ({
    background: "#2563eb",
    color: "#fff",
    padding: "12px 16px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    fontWeight: 600,
    fontSize: 15,
  }),
  body: (): React.CSSProperties => ({
    flex: 1,
    overflowY: "auto",
    padding: 16,
    display: "flex",
    flexDirection: "column",
    gap: 12,
  }),
  input: (dark: boolean): React.CSSProperties => ({
    border: `1px solid ${dark ? "#45475a" : "#e2e8f0"}`,
    borderRadius: 8,
    padding: "8px 12px",
    fontSize: 14,
    background: dark ? "#313244" : "#f8fafc",
    color: dark ? "#cdd6f4" : "#1e293b",
    outline: "none",
    width: "100%",
    boxSizing: "border-box",
  }),
  btn: (primary: boolean): React.CSSProperties => ({
    padding: "8px 16px",
    borderRadius: 8,
    border: "none",
    cursor: "pointer",
    fontWeight: 600,
    fontSize: 13,
    background: primary ? "#2563eb" : "#e2e8f0",
    color: primary ? "#fff" : "#1e293b",
  }),
  badge: (type: "ok" | "esc"): React.CSSProperties => ({
    display: "inline-block",
    padding: "2px 8px",
    borderRadius: 99,
    fontSize: 11,
    fontWeight: 700,
    background: type === "ok" ? "#dcfce7" : "#fef3c7",
    color: type === "ok" ? "#166534" : "#92400e",
    marginBottom: 4,
  }),
};

export function RagWikiWidget({
  apiUrl,
  subdomain,
  placeholder = "Bir soru sorun…",
  theme = "light",
  position = "bottom-right",
}: Props) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [lastQ, setLastQ] = useState("");
  const [writebackText, setWritebackText] = useState("");
  const [wbSent, setWbSent] = useState(false);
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

  return (
    <>
      <button style={S.fab(open, position)} onClick={() => setOpen(true)}>
        💬
      </button>

      {open && (
        <div style={S.panel(position, dark)}>
          <div style={S.header(dark)}>
            <span>📖 rag-wiki</span>
            <button
              onClick={() => setOpen(false)}
              style={{ background: "none", border: "none", color: "#fff", cursor: "pointer", fontSize: 18 }}
            >
              ×
            </button>
          </div>

          <div style={S.body()}>
            {/* Input */}
            <div style={{ display: "flex", gap: 8 }}>
              <input
                style={S.input(dark)}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleQuery()}
                placeholder={placeholder}
                disabled={loading}
              />
              <button style={S.btn(true)} onClick={handleQuery} disabled={loading}>
                {loading ? "…" : "Sor"}
              </button>
            </div>

            {/* Error */}
            {error && <div style={{ color: "#ef4444", fontSize: 13 }}>{error}</div>}

            {/* Answer */}
            {result?.answer && (
              <div>
                <span style={S.badge("ok")}>✓ {(result.confidence * 100).toFixed(0)}%</span>
                <div style={{ lineHeight: 1.6, whiteSpace: "pre-wrap" }}>{result.answer}</div>
                {result.sources.length > 0 && (
                  <div style={{ marginTop: 8, fontSize: 12, opacity: 0.6 }}>
                    {result.sources.map((s) => (
                      <span key={s} style={{ marginRight: 6 }}>
                        [{s}]
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Escalation + writeback */}
            {result && !result.answer && (
              <div>
                <span style={S.badge("esc")}>⚠ {result.escalation}</span>
                <div style={{ fontSize: 13, marginBottom: 8 }}>{result.reason}</div>
                {!wbSent ? (
                  <>
                    <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 4 }}>
                      Cevabı biliyor musunuz? Yazın, wiki'ye eklensin:
                    </div>
                    <textarea
                      style={{ ...S.input(dark), height: 72, resize: "none" }}
                      value={writebackText}
                      onChange={(e) => setWritebackText(e.target.value)}
                      placeholder="Doğru cevabı yazın…"
                    />
                    <button
                      style={{ ...S.btn(true), marginTop: 6, width: "100%" }}
                      onClick={handleWriteback}
                      disabled={!writebackText.trim()}
                    >
                      Wiki'ye Kaydet
                    </button>
                  </>
                ) : (
                  <div style={{ color: "#16a34a", fontSize: 13 }}>✓ Teşekkürler, kaydedildi.</div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
