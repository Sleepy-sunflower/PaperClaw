import { useEffect, useRef, useState } from "react";
import type { PDFDocumentLoadingTask, PDFDocumentProxy } from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

export function PdfPreview({
  filename,
  url,
}: {
  filename: string;
  url: string;
}): JSX.Element {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [document, setDocument] = useState<PDFDocumentProxy | null>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [retry, setRetry] = useState(0);
  const [error, setError] = useState(false);
  const [rendered, setRendered] = useState(false);

  useEffect(() => {
    let disposed = false;
    let loading: PDFDocumentLoadingTask | null = null;
    setDocument(null);
    setPageNumber(1);
    setError(false);
    setRendered(false);
    void import("pdfjs-dist")
      .then(({ GlobalWorkerOptions, getDocument }) => {
        if (disposed) return null;
        GlobalWorkerOptions.workerSrc = workerUrl;
        loading = getDocument({ url });
        return loading.promise;
      })
      .then((pdf) => {
        if (!disposed && pdf) setDocument(pdf);
      })
      .catch(() => {
        if (!disposed) setError(true);
      });
    return () => {
      disposed = true;
      void loading?.destroy();
    };
  }, [url, retry]);

  useEffect(() => {
    if (!document) return;
    let disposed = false;
    let renderTask: ReturnType<
      Awaited<ReturnType<typeof document.getPage>>["render"]
    > | null = null;
    setRendered(false);
    void document
      .getPage(pageNumber)
      .then((page) => {
        if (disposed) return;
        const canvas = canvasRef.current;
        const context = canvas?.getContext("2d");
        if (!canvas || !context) throw new Error("canvas unavailable");
        const viewport = page.getViewport({ scale: 1.35 });
        const pixelRatio = window.devicePixelRatio || 1;
        canvas.width = Math.floor(viewport.width * pixelRatio);
        canvas.height = Math.floor(viewport.height * pixelRatio);
        canvas.style.width = `${viewport.width}px`;
        canvas.style.height = `${viewport.height}px`;
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
        renderTask = page.render({ canvas, canvasContext: context, viewport });
        return renderTask.promise;
      })
      .then(() => {
        if (!disposed) setRendered(true);
      })
      .catch(() => {
        if (!disposed) setError(true);
      });
    return () => {
      disposed = true;
      renderTask?.cancel();
    };
  }, [document, pageNumber]);

  return (
    <div>
      <p>{filename}</p>
      {error ? (
        <p role="alert">
          预览没有载入。文件可能损坏或浏览器暂时不可用。
          <button onClick={() => setRetry((value) => value + 1)}>
            重试预览
          </button>
        </p>
      ) : null}
      {!error && (!document || !rendered) ? <p>正在载入预览。</p> : null}
      {document ? (
        <>
          <p>
            <button
              disabled={pageNumber <= 1}
              onClick={() => setPageNumber((value) => value - 1)}
            >
              上一页
            </button>{" "}
            第 {pageNumber} / {document.numPages} 页{" "}
            <button
              disabled={pageNumber >= document.numPages}
              onClick={() => setPageNumber((value) => value + 1)}
            >
              下一页
            </button>
          </p>
          <div style={{ maxHeight: "70vh", overflow: "auto" }}>
            <canvas
              ref={canvasRef}
              aria-label={`${filename} 第 ${pageNumber} 页`}
              style={{ maxWidth: "100%" }}
            />
          </div>
        </>
      ) : null}
    </div>
  );
}
