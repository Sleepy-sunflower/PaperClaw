import { Fragment, useEffect, useId, useRef, useState } from "react";
import { Feedback } from "../components/Presentation";
import { fetchOriginalPdf } from "../originalPdf";
import type { QuestionSource } from "../questionStream";
import { PdfPreview } from "./PdfPreview";

type Preview = {
  source: QuestionSource;
  url: string;
  trigger: HTMLButtonElement;
};

type PassageListProps = {
  sources: QuestionSource[];
  answer: string;
  token: string;
  onSessionEnded: () => void;
  previewSelected: boolean;
  onPreviewSelected: () => void;
};

type Detail = "papers" | "passages" | "keywords";

export function ReaderCitations({
  keywords,
  ...passageProps
}: PassageListProps & { keywords?: string[] }): JSX.Element {
  const [active, setActive] = useState<Detail | null>(null);
  const detailId = useId();
  const { sources } = passageProps;
  const papers = new Map(
    sources.map((source) => [source.paper_id, source.filename]),
  );
  const controls: { detail: Detail; label: string }[] = [
    { detail: "papers", label: papers.size + " 篇文献" },
    { detail: "passages", label: sources.length + " 个片段" },
    { detail: "keywords", label: (keywords?.length ?? 0) + " 个关键词" },
  ];

  return (
    <section className="reader-citations" aria-label="回答出处">
      <h4>参考资料</h4>
      {keywords === undefined ? (
        <PassageList {...passageProps} />
      ) : (
        <>
          <p className="reader-reference-summary">
            参考了：
            {controls.map(({ detail, label }, index) => (
              <Fragment key={detail}>
                {index > 0 && " · "}
                <button
                  type="button"
                  aria-controls={detailId}
                  aria-expanded={active === detail}
                  onClick={() => setActive(active === detail ? null : detail)}
                >
                  {label}
                </button>
              </Fragment>
            ))}
          </p>
          <div
            id={detailId}
            className="reader-reference-details"
            hidden={!active}
          >
            {active === "papers" &&
              (papers.size ? (
                <ul aria-label="文献列表">
                  {Array.from(papers, ([id, filename]) => (
                    <li key={id}>{filename}</li>
                  ))}
                </ul>
              ) : (
                <p>无参考文献</p>
              ))}
            {active === "passages" && <PassageList {...passageProps} />}
            {active === "keywords" && (
              <p>
                检索词：
                {keywords.length ? keywords.join(" · ") : "未使用关键词"}
              </p>
            )}
          </div>
        </>
      )}
    </section>
  );
}

function PassageList({
  sources,
  answer,
  token,
  onSessionEnded,
  previewSelected,
  onPreviewSelected,
}: PassageListProps): JSX.Element {
  const pending = useRef<{ index: number; controller: AbortController } | null>(
    null,
  );
  const url = useRef<string | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const key = useId();
  const [expanded, setExpanded] = useState<number[]>([]);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [loading, setLoading] = useState<number | null>(null);
  const [error, setError] = useState<{ index: number; message: string } | null>(
    null,
  );
  const cited = new Set(
    Array.from(answer.matchAll(/\[([\d]+(?:\s*[,，]\s*\d+)*)\]/g)).flatMap(
      (match) => match[1].split(/[,，]/).map(Number),
    ),
  );

  useEffect(
    () => () => {
      const active = pending.current;
      pending.current = null;
      active?.controller.abort();
      if (url.current) URL.revokeObjectURL(url.current);
      url.current = null;
    },
    [],
  );

  useEffect(() => {
    if (preview) heading.current?.focus();
  }, [preview]);

  useEffect(() => {
    if (previewSelected) return;
    const active = pending.current;
    if (active) {
      pending.current = null;
      active.controller.abort();
      setLoading(null);
    }
    if (url.current) clearPreview();
  }, [previewSelected]);

  function clearPreview(): void {
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = null;
    setPreview(null);
  }

  function toggle(index: number): void {
    if (!expanded.includes(index)) {
      setExpanded([...expanded, index]);
      return;
    }
    setExpanded(expanded.filter((value) => value !== index));
    if (pending.current?.index === index) {
      const { controller } = pending.current;
      pending.current = null;
      controller.abort();
      setLoading(null);
    }
    if (preview?.source.source_index === index) clearPreview();
    if (error?.index === index) setError(null);
  }

  async function openSource(
    source: QuestionSource,
    trigger: HTMLButtonElement,
  ) {
    onPreviewSelected();
    pending.current?.controller.abort();
    const controller = new AbortController();
    const index = source.source_index;
    pending.current = { index, controller };
    const timer = window.setTimeout(() => controller.abort(), 15000);
    clearPreview();
    setError(null);
    setLoading(index);
    try {
      const response = await fetchOriginalPdf(
        source.file_id,
        token,
        controller.signal,
      );
      if (pending.current?.controller !== controller) return;
      if (response.status === 401) {
        onSessionEnded();
        return;
      }
      if (response.status === 404) {
        setError({
          index,
          message: "出处已不可用。原件可能已删除，请重新提问。",
        });
        return;
      }
      if (!response.ok) throw new Error("original unavailable");
      const blob = await response.blob();
      if (pending.current?.controller !== controller) return;
      if (controller.signal.aborted) throw new Error("original timed out");
      const nextUrl = URL.createObjectURL(blob);
      url.current = nextUrl;
      setPreview({ source, url: nextUrl, trigger });
    } catch {
      if (pending.current?.controller === controller) {
        setError({
          index,
          message: "PDF 没有打开。网络或文件可能暂时不可用，请重试。",
        });
      }
    } finally {
      window.clearTimeout(timer);
      if (pending.current?.controller === controller) {
        pending.current = null;
        setLoading(null);
      }
    }
  }

  return (
    <>
      {!sources.length && <p>无参考片段</p>}
      <ol aria-label="本地片段">
        {sources.map((source) => {
          const index = source.source_index;
          const open = expanded.includes(index);
          const sectionId = key + "-" + index;
          return (
            <li key={index}>
              <button
                type="button"
                className="reader-citation-toggle"
                aria-expanded={open}
                aria-controls={sectionId}
                onClick={() => toggle(index)}
              >
                <span>
                  [{index}] {source.filename} · 第 {source.page} 页
                </span>
                {cited.has(index) && (
                  <span className="reader-cited">已引用</span>
                )}
                {source.cosine_similarity !== undefined && (
                  <span className="reader-hit-method">
                    余弦相似度 {source.cosine_similarity.toFixed(2)}
                  </span>
                )}
                {!!source.matched_keywords?.length && (
                  <span className="reader-hit-method">
                    关键词 {source.matched_keywords.join(" · ")}
                  </span>
                )}
              </button>
              <div
                id={sectionId}
                hidden={!open}
                className="reader-citation-excerpt"
              >
                {open && (
                  <>
                    <blockquote>{source.excerpt}</blockquote>
                    <button
                      type="button"
                      onClick={(event) =>
                        void openSource(source, event.currentTarget)
                      }
                    >
                      查看 PDF 第 {source.page} 页
                    </button>
                    {loading === index && <Feedback>正在打开原文。</Feedback>}
                    {error?.index === index && (
                      <Feedback error>{error.message}</Feedback>
                    )}
                  </>
                )}
              </div>
            </li>
          );
        })}
      </ol>
      {preview && (
        <section className="panel preview-panel" aria-label="PDF 预览">
          <div className="preview-heading">
            <h3 ref={heading} tabIndex={-1}>
              {preview.source.filename}
            </h3>
            <button
              type="button"
              onClick={() => {
                clearPreview();
                preview.trigger.focus();
              }}
            >
              关闭预览
            </button>
          </div>
          <PdfPreview
            key={preview.url}
            filename={preview.source.filename}
            url={preview.url}
            initialPage={preview.source.page}
          />
        </section>
      )}
    </>
  );
}
