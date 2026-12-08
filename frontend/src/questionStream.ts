export type QuestionInput = { question: string; agent_id: string };
export type QuestionSource = {
  source_index: number;
  chunk_id: string;
  paper_id: string;
  file_id: string;
  filename: string;
  page: number;
  excerpt: string;
  cosine_similarity?: number;
  matched_keywords?: string[];
};

type Outcome = "answered" | "no_match";
type Handlers = {
  sources: (sources: QuestionSource[]) => void;
  delta: (text: string) => void;
  keywords?: (terms: string[]) => void;
};

function isSource(value: unknown): value is QuestionSource {
  if (!value || typeof value !== "object") return false;
  const source = value as Partial<QuestionSource>;
  return (
    typeof source.source_index === "number" &&
    Number.isInteger(source.source_index) &&
    source.source_index > 0 &&
    typeof source.page === "number" &&
    Number.isInteger(source.page) &&
    source.page > 0 &&
    typeof source.chunk_id === "string" &&
    typeof source.paper_id === "string" &&
    typeof source.file_id === "string" &&
    typeof source.filename === "string" &&
    typeof source.excerpt === "string" &&
    (source.cosine_similarity === undefined ||
      Number.isFinite(source.cosine_similarity)) &&
    (source.matched_keywords === undefined ||
      (Array.isArray(source.matched_keywords) &&
        source.matched_keywords.every((term) => typeof term === "string")))
  );
}

export async function readQuestionStream(
  response: Response,
  handlers: Handlers,
): Promise<Outcome> {
  const reader = response.body?.getReader();
  if (!reader) throw new Error("missing answer stream");

  const decoder = new TextDecoder();
  const separator = /\r?\n\r?\n/;
  let remaining = "";
  let hasSources = false;
  let hasText = false;
  try {
    for (;;) {
      const chunk = await reader.read();
      if (chunk.done) {
        throw new Error("answer ended without a terminal event");
      }
      remaining += decoder.decode(chunk.value, { stream: true });
      let boundary = separator.exec(remaining);
      while (boundary) {
        const lines = remaining.slice(0, boundary.index).split(/\r?\n/);
        remaining = remaining.slice(boundary.index + boundary[0].length);
        boundary = separator.exec(remaining);
        const event = lines
          .find((line) => line.startsWith("event:"))
          ?.slice(6)
          .trim();
        if (!event) continue;
        const body = JSON.parse(
          lines
            .filter((line) => line.startsWith("data:"))
            .map((line) => line.slice(5).replace(/^ /, ""))
            .join("\n"),
        );
        if (event === "error" || body.code !== "ok") {
          throw new Error("answer streaming error");
        }
        if (
          event === "sources" &&
          !hasSources &&
          Array.isArray(body.data) &&
          body.data.length > 0 &&
          body.data.every(isSource)
        ) {
          hasSources = true;
          handlers.sources(body.data);
        } else if (
          event === "delta" &&
          hasSources &&
          typeof body.data?.text === "string"
        ) {
          hasText = hasText || Boolean(body.data.text.trim());
          handlers.delta(body.data.text);
        } else if (event === "done") {
          const outcome = body.data?.outcome;
          const terms = body.data?.keywords;
          if (terms !== undefined) {
            if (
              !Array.isArray(terms) ||
              !terms.every((term: unknown) => typeof term === "string")
            )
              throw new Error("invalid retrieval keywords");
            handlers.keywords?.(terms);
          }
          if (outcome === "no_match" && !hasSources) return outcome;
          if (outcome === "answered" && hasText) return outcome;
          throw new Error("invalid answer outcome");
        } else {
          throw new Error("invalid answer event");
        }
      }
    }
  } finally {
    // Also cancel a response whose server sent a terminal event but kept it open.
    void reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
