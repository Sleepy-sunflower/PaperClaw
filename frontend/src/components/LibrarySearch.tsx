import { useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Feedback } from "./Presentation";

export type SearchHit = {
  chunk_id: string;
  paper_id: string;
  file_id: string;
  filename: string;
  page: number;
  excerpt: string;
  cosine_similarity?: number;
};

type Mode = "vector" | "keyword";
type SearchState =
  | { kind: "idle" | "loading" }
  | { kind: "results"; hits: SearchHit[]; query: string; mode: Mode }
  | { kind: "error"; message: string };

const SEARCH_TIMEOUT_MS = 15000;
const RESULT_COUNTS = [1, 2, 3, 4, 5];

function emphasizeKeywordMatches(excerpt: string, query: string): ReactNode {
  // Match the whitespace recognized by Python str.split().
  const terms = new Set(
    query.split(/[\p{White_Space}\u001c-\u001f]+/u).filter(Boolean),
  );
  const ranges: { start: number; end: number }[] = [];
  for (const term of terms) {
    const literal = term.replace(/[.*+?^{}()|[\]\\$]/g, "\\$&");
    // A lookahead finds overlapping occurrences without consuming their text.
    const matches = excerpt.matchAll(
      new RegExp("(?=(" + literal + "))", "giu"),
    );
    for (const match of matches) {
      ranges.push({ start: match.index, end: match.index + match[1].length });
    }
  }
  if (ranges.length === 0) return excerpt;
  ranges.sort((left, right) => left.start - right.start);
  const merged: typeof ranges = [];
  for (const range of ranges) {
    const previous = merged[merged.length - 1];
    if (previous && range.start < previous.end) {
      previous.end = Math.max(previous.end, range.end);
    } else {
      merged.push(range);
    }
  }
  const nodes: ReactNode[] = [];
  let cursor = 0;
  for (const { start, end } of merged) {
    nodes.push(excerpt.slice(cursor, start));
    nodes.push(<strong key={start}>{excerpt.slice(start, end)}</strong>);
    cursor = end;
  }
  nodes.push(excerpt.slice(cursor));
  return nodes;
}

export function LibrarySearch({
  token,
  busyFiles,
  onSessionEnded,
  onOpenSource,
}: {
  token: string;
  busyFiles: Record<string, string>;
  onSessionEnded: () => void;
  onOpenSource: (hit: SearchHit, trigger: HTMLButtonElement) => void;
}): JSX.Element {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<Mode>("vector");
  const [resultCount, setResultCount] = useState(3);
  const [showSimilarity, setShowSimilarity] = useState(false);
  const [state, setState] = useState<SearchState>({ kind: "idle" });
  const active = useRef<AbortController | null>(null);

  useEffect(() => cancelSearch, [token]);

  function cancelSearch(): void {
    const controller = active.current;
    active.current = null;
    controller?.abort();
  }

  function clearSearch(): void {
    cancelSearch();
    setState({ kind: "idle" });
  }

  async function search(event?: FormEvent<HTMLFormElement>): Promise<void> {
    event?.preventDefault();
    cancelSearch();
    const q = query.trim();
    if (q.length === 0 || [...q].length > 200) {
      setState({ kind: "error", message: "请输入 1 至 200 个字符后再检索。" });
      return;
    }

    const controller = new AbortController();
    active.current = controller;
    const timer = window.setTimeout(
      () => controller.abort(),
      SEARCH_TIMEOUT_MS,
    );
    const params = new URLSearchParams({ q, mode });
    setState({ kind: "loading" });
    try {
      const response = await fetch(`/api/v1/search?${params}`, {
        headers: { Authorization: `Bearer ${token}` },
        signal: controller.signal,
      });
      if (active.current !== controller) return;
      if (response.status === 401) {
        onSessionEnded();
        return;
      }
      if (response.status === 503 && mode === "vector") {
        setState({
          kind: "error",
          message: "向量检索失败。嵌入服务暂不可用。请重试，或选择关键词检索。",
        });
        return;
      }
      if (!response.ok) throw new Error("search unavailable");
      const body = (await response.json()) as { data: SearchHit[] };
      if (!Array.isArray(body.data)) throw new Error("invalid search results");
      if (active.current === controller) {
        setState({ kind: "results", hits: body.data, query: q, mode });
      }
    } catch {
      if (active.current !== controller) return;
      setState({
        kind: "error",
        message: controller.signal.aborted
          ? "检索超时。服务可能暂时无响应，请重试。"
          : "检索失败。网络或服务可能暂时不可用，请重试。",
      });
    } finally {
      if (active.current === controller) active.current = null;
      window.clearTimeout(timer);
    }
  }

  return (
    <section
      className="panel search-panel"
      aria-labelledby="library-search-title"
    >
      <h3 id="library-search-title">检索文献正文</h3>
      <form className="search-controls" onSubmit={search}>
        <label className="search-query">
          查询内容
          <input
            type="search"
            value={query}
            onChange={(event) => {
              setQuery(event.currentTarget.value);
              clearSearch();
            }}
            required
          />
        </label>
        <label>
          检索方式
          <select
            value={mode}
            onChange={(event) => {
              setMode(
                event.currentTarget.value === "keyword" ? "keyword" : "vector",
              );
              clearSearch();
            }}
          >
            <option value="vector">向量检索</option>
            <option value="keyword">关键词检索</option>
          </select>
        </label>
        <button type="submit" className="button-primary">
          检索
        </button>
      </form>
      <div className="search-display">
        <label>
          显示条数
          <select
            value={resultCount}
            onChange={(event) =>
              setResultCount(Number(event.currentTarget.value))
            }
          >
            {RESULT_COUNTS.map((count) => (
              <option key={count} value={count}>
                {count}
              </option>
            ))}
          </select>
        </label>
        {mode === "vector" ? (
          <label>
            <input
              type="checkbox"
              checked={showSimilarity}
              onChange={(event) =>
                setShowSimilarity(event.currentTarget.checked)
              }
            />
            显示余弦相似度
          </label>
        ) : null}
      </div>
      {state.kind === "loading" ? (
        <Feedback>正在检索本地片段。</Feedback>
      ) : null}
      {state.kind === "error" ? (
        <Feedback error>
          {state.message}
          <button type="button" onClick={() => void search()}>
            重试检索
          </button>
        </Feedback>
      ) : null}
      {state.kind === "results" &&
        (state.hits.length === 0 ? (
          <Feedback>没有找到相关本地片段。</Feedback>
        ) : (
          <ol className="search-results" aria-label="检索结果">
            {state.hits.slice(0, resultCount).map((hit) => {
              const similarity = hit.cosine_similarity;
              const showScore =
                state.mode === "vector" &&
                showSimilarity &&
                typeof similarity === "number" &&
                Number.isFinite(similarity);
              return (
                <li key={hit.chunk_id}>
                  <div className="search-source">
                    <p>
                      <strong>{hit.filename}</strong>
                      <span className="muted">本地片段 · 第 {hit.page} 页</span>
                      {showScore ? (
                        <span className="muted">
                          余弦相似度 {similarity.toFixed(2)}
                        </span>
                      ) : null}
                    </p>
                    <button
                      type="button"
                      disabled={Boolean(busyFiles[hit.file_id])}
                      onClick={(event) =>
                        onOpenSource(hit, event.currentTarget)
                      }
                    >
                      查看原文
                    </button>
                  </div>
                  <blockquote>
                    {state.mode === "keyword"
                      ? emphasizeKeywordMatches(hit.excerpt, state.query)
                      : hit.excerpt}
                  </blockquote>
                </li>
              );
            })}
          </ol>
        ))}
    </section>
  );
}
