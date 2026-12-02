import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { clearToken, readToken } from "../auth";
import { fetchOriginalPdf } from "../originalPdf";
import { PdfPreview } from "./PdfPreview";
import { DeleteConfirmation } from "../components/DeleteConfirmation";
import { LibrarySearch } from "../components/LibrarySearch";
import { formatFileSize } from "../formatFileSize";
import {
  DocumentIcon,
  Feedback,
  StatusBadge,
} from "../components/Presentation";

type PaperFile = {
  id: string;
  filename: string;
  size_bytes: number;
  page_count: number | null;
  created_at: string;
  status: string;
};
type TaskData = { status: string; log: string[] };
type OriginalFile = Pick<PaperFile, "id" | "filename">;
type PreviewSource = {
  file: OriginalFile;
  page?: number;
  trigger?: HTMLButtonElement;
};
type FileRetry =
  | (PreviewSource & { action: "preview" })
  | { file: OriginalFile; action: "download" };

const POLL_MS = 400;
export const SESSION_TIMEOUT_MS = 10000;

export function LibraryPage(): JSX.Element {
  const token = readToken();
  const navigate = useNavigate();
  const [username, setUsername] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const [files, setFiles] = useState<PaperFile[]>([]);
  const [listState, setListState] = useState<"loading" | "ready" | "error">(
    "loading",
  );
  const [statuses, setStatuses] = useState<string[]>([]);
  const [log, setLog] = useState<string[]>([]);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [pollVersion, setPollVersion] = useState(0);
  const [error, setError] = useState("");
  const [fileError, setFileError] = useState("");
  const [retryFile, setRetryFile] = useState<FileRetry | null>(null);
  const [busyFiles, setBusyFiles] = useState<Record<string, string>>({});
  const fileLocks = useRef(new Set<string>());
  const uploadLock = useRef(false);
  const deleteLock = useRef(false);
  const previewRequest = useRef(0);
  const [uploading, setUploading] = useState(false);
  const [deleteError, setDeleteError] = useState("");
  const listHeading = useRef<HTMLHeadingElement>(null);
  const previewHeading = useRef<HTMLHeadingElement>(null);
  const fileButtons = useRef(new Map<string, HTMLButtonElement>());
  const deleteTrigger = useRef<HTMLButtonElement | null>(null);
  const [preview, setPreview] = useState<
    (PreviewSource & { url: string }) | null
  >(null);
  const [deleteTarget, setDeleteTarget] = useState<PaperFile | null>(null);
  const [deleting, setDeleting] = useState(false);
  const deletingIds = useRef(new Set<string>());
  const deletedIds = useRef(new Set<string>());

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    const controller = new AbortController();
    const timer = window.setTimeout(
      () => controller.abort(),
      SESSION_TIMEOUT_MS,
    );
    fetch("/api/v1/sessions/current", {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(async (response) => {
        if (response.status === 401) {
          clearToken();
          navigate("/login");
          return;
        }
        if (!response.ok) {
          if (!cancelled) setFailed(true);
          return;
        }
        const body = (await response.json()) as { data: { username: string } };
        if (!cancelled) setUsername(body.data.username);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      cancelled = true;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [token, navigate]);

  const loadFiles = useCallback(async (): Promise<void> => {
    if (!token) return;
    try {
      const response = await fetch("/api/v1/paper-files", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.status === 401) {
        clearToken();
        navigate("/login");
        return;
      }
      if (!response.ok) throw new Error("file list unavailable");
      const body = (await response.json()) as { data: PaperFile[] };
      if (!Array.isArray(body.data)) throw new Error("invalid file list");
      setFiles(body.data.filter((file) => !deletedIds.current.has(file.id)));
      setListState("ready");
    } catch {
      setListState("error");
    }
  }, [token, navigate]);

  useEffect(() => {
    void loadFiles();
  }, [loadFiles]);

  useEffect(() => {
    if (!token || !taskId) return;
    let cancelled = false;
    let timer = 0;
    async function poll(): Promise<void> {
      if (deletingIds.current.has(taskId!)) return;
      try {
        const response = await fetch(`/api/v1/paper-tasks/${taskId}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (cancelled || deletingIds.current.has(taskId!)) return;
        if (!response.ok) {
          setTaskId(null);
          setError("任务状态没有读到。网络可能中断。留在此页再试。");
          return;
        }
        const body = (await response.json()) as { data: TaskData };
        if (cancelled || deletingIds.current.has(taskId!)) return;
        const data = body.data;
        setStatuses((previous) =>
          previous[previous.length - 1] === data.status
            ? previous
            : [...previous, data.status],
        );
        setLog(data.log);
        void loadFiles();
        if (data.status === "已可检索") {
          setTaskId(null);
          return;
        }
        if (data.status === "失败") {
          setTaskId(null);
          setError("处理没有成功。这份文献没有入库。检查后再传一次。");
          return;
        }
        timer = window.setTimeout(poll, POLL_MS);
      } catch {
        if (!cancelled && !deletingIds.current.has(taskId!)) {
          setTaskId(null);
          setError("任务状态没有读到。网络可能中断。留在此页再试。");
        }
      }
    }
    void poll();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [token, taskId, loadFiles, pollVersion]);

  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );

  useEffect(() => {
    if (preview) previewHeading.current?.focus();
  }, [preview]);
  useEffect(
    () => () => {
      previewRequest.current += 1;
    },
    [],
  );

  function releaseFile(id: string): void {
    fileLocks.current.delete(id);
    setBusyFiles((previous) => {
      const next = { ...previous };
      delete next[id];
      return next;
    });
  }

  function lockFile(id: string, action: string): boolean {
    if (fileLocks.current.has(id)) return false;
    fileLocks.current.add(id);
    setBusyFiles((previous) => ({ ...previous, [id]: action }));
    return true;
  }

  function focusFile(id: string): void {
    (fileButtons.current.get(id) ?? listHeading.current)?.focus();
  }

  function closePreview(): void {
    previewRequest.current += 1;
    setPreview(null);
    if (preview?.trigger?.isConnected) preview.trigger.focus();
    else if (preview) focusFile(preview.file.id);
  }

  async function onUpload(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!token || uploadLock.current) return;
    const input = event.currentTarget.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement | null;
    const picked = input?.files?.[0];
    if (!picked) return;
    uploadLock.current = true;
    setUploading(true);
    setError("");
    const form = new FormData();
    form.append("file", picked);
    try {
      const response = await fetch("/api/v1/papers", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      });
      if (response.status !== 202) {
        setError("上传没有成功。只接受不超过 20MB 的 PDF。换一份文件再试。");
        return;
      }
      const body = (await response.json()) as {
        data: { task_id: string; status: string };
      };
      setStatuses([body.data.status]);
      setLog([]);
      setTaskId(body.data.task_id);
      void loadFiles();
    } catch {
      setError("上传没有成功。网络可能中断。留在此页再试。");
    } finally {
      uploadLock.current = false;
      setUploading(false);
    }
  }

  async function fetchOriginal(file: OriginalFile): Promise<Blob | null> {
    if (!token) throw new Error("session ended");
    const response = await fetchOriginalPdf(file.id, token);
    if (response.status === 401) {
      clearToken();
      navigate("/login");
      throw new Error("session ended");
    }
    if (response.status === 404) return null;
    if (!response.ok) throw new Error("original unavailable");
    return response.blob();
  }

  async function onPreview(source: PreviewSource): Promise<void> {
    const { file, page } = source;
    if (!lockFile(file.id, "preview")) return;
    const generation = ++previewRequest.current;
    setPreview(null);
    setFileError("");
    setRetryFile(null);
    try {
      const blob = await fetchOriginal(file);
      if (generation !== previewRequest.current) return;
      if (!blob || deletedIds.current.has(file.id)) {
        if (page !== undefined) {
          setFileError("出处已无法打开。原文件可能已被删除，请重新检索。");
        } else {
          setFileError("预览没有载入。文件可能暂时不可用。请重试。");
          setRetryFile({ ...source, action: "preview" });
        }
        return;
      }
      setPreview({
        ...source,
        url: URL.createObjectURL(blob),
      });
    } catch {
      if (generation === previewRequest.current) {
        setFileError("预览没有载入。网络或文件可能暂时不可用。请重试。");
        setRetryFile({ ...source, action: "preview" });
      }
    } finally {
      releaseFile(file.id);
    }
  }

  async function onDownload(file: OriginalFile): Promise<void> {
    if (!lockFile(file.id, "download")) return;
    setFileError("");
    setRetryFile(null);
    try {
      const blob = await fetchOriginal(file);
      if (!blob) throw new Error("original unavailable");
      const url = URL.createObjectURL(blob);
      try {
        const link = document.createElement("a");
        link.href = url;
        link.download = file.filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
      } finally {
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    } catch {
      setFileError("下载没有成功。网络或文件可能暂时不可用。请重试。");
      setRetryFile({ file, action: "download" });
    } finally {
      releaseFile(file.id);
    }
  }

  async function confirmDelete(): Promise<void> {
    if (!deleteTarget || !token || deleteLock.current) return;
    const file = deleteTarget;
    deleteLock.current = true;
    setDeleteError("");
    setFileError("");
    setDeleting(true);
    deletingIds.current.add(file.id);
    try {
      const response = await fetch(`/api/v1/paper-files/${file.id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!response.ok) throw new Error("delete failed");
      deletedIds.current.add(file.id);
      setFiles((previous) => previous.filter((item) => item.id !== file.id));
      if (taskId === file.id) setTaskId(null);
      if (preview?.file.id === file.id) {
        previewRequest.current += 1;
        setPreview(null);
      }
      setDeleteTarget(null);
      window.setTimeout(() => listHeading.current?.focus(), 0);
      void loadFiles();
    } catch {
      setDeleteError("删除没有成功。网络或服务可能暂时不可用。请重试。");
      setPollVersion((previous) => previous + 1);
    } finally {
      deletingIds.current.delete(file.id);
      deleteLock.current = false;
      setDeleting(false);
    }
  }

  if (!token) return <Navigate to="/login" replace />;
  if (failed)
    return (
      <Feedback error>
        文献列表没有载入。可能是网络中断。刷新页面再试。
      </Feedback>
    );
  if (!username) return <Feedback>正在读取你的文献。</Feedback>;
  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow muted">属于你的阅读空间</span>
          <h2>文献库</h2>
          <p>收藏原文，慢慢读懂。</p>
        </div>
      </header>
      <form
        className="panel upload-panel"
        aria-label="上传"
        onSubmit={onUpload}
      >
        <div className="upload-copy">
          <span className="upload-icon">
            <DocumentIcon />
          </span>
          <div>
            <h3>添加一份文献</h3>
            <p id="upload-help">PDF · 最大 20 MiB</p>
          </div>
        </div>
        <div className="upload-controls">
          <div className="file-field">
            <label htmlFor="pdf-file">选择 PDF 文件</label>
            <input
              id="pdf-file"
              type="file"
              name="file"
              accept="application/pdf"
              aria-describedby="upload-help"
              disabled={uploading}
            />
          </div>
          <button className="button-primary" type="submit" disabled={uploading}>
            {uploading ? "正在上传。" : "上传"}
          </button>
        </div>
      </form>
      {statuses.length > 0 ? (
        <section className="panel task-panel" aria-label="处理任务">
          <div className="task-summary">
            <h3>最近的上传</h3>
            <div role="status" aria-label="当前处理状态">
              <StatusBadge status={statuses[statuses.length - 1]} />
            </div>
          </div>
          <details>
            <summary>查看处理详情</summary>
            <div role="region" aria-label="处理详情">
              <ol className="task-history" aria-label="观察到的状态">
                {statuses.map((status, index) => (
                  <li key={index}>{status}</li>
                ))}
              </ol>
              <ul className="task-steps" aria-label="处理步骤">
                {log.map((entry, index) => (
                  <li key={index}>{entry}</li>
                ))}
              </ul>
            </div>
          </details>
        </section>
      ) : null}
      {error ? <Feedback error>{error}</Feedback> : null}
      <LibrarySearch
        token={token}
        busyFiles={busyFiles}
        onSessionEnded={() => {
          clearToken();
          navigate("/login");
        }}
        onOpenSource={(hit, trigger) =>
          void onPreview({
            file: { id: hit.file_id, filename: hit.filename },
            page: hit.page,
            trigger,
          })
        }
      />
      {fileError ? (
        <>
          <Feedback error>{fileError}</Feedback>
          {retryFile ? (
            <button
              onClick={() =>
                void (retryFile.action === "preview"
                  ? onPreview(retryFile)
                  : onDownload(retryFile.file))
              }
            >
              重试{retryFile.action === "preview" ? "预览" : "下载"}
            </button>
          ) : null}
        </>
      ) : null}
      {preview ? (
        <section className="panel preview-panel" aria-label="PDF 预览">
          <div className="preview-heading">
            <div>
              <span className="eyebrow">原文预览</span>
              <h3 ref={previewHeading} tabIndex={-1}>
                {preview.file.filename}
              </h3>
            </div>
            <div className="file-actions">
              <button
                disabled={Boolean(busyFiles[preview.file.id])}
                onClick={() => void onDownload(preview.file)}
              >
                下载原件
              </button>
              <button onClick={closePreview}>关闭预览</button>
            </div>
          </div>
          <PdfPreview
            key={preview.url}
            filename={preview.file.filename}
            url={preview.url}
            initialPage={preview.page}
          />
        </section>
      ) : null}
      <section aria-labelledby="file-list-title">
        <div className="list-header">
          <h3 id="file-list-title" ref={listHeading} tabIndex={-1}>
            我的文献
          </h3>
          <p>文件与处理状态，一目了然</p>
        </div>
        {listState === "loading" ? (
          <Feedback>正在读取文件列表。</Feedback>
        ) : null}
        {listState === "error" ? (
          <Feedback error>
            文件列表没有载入。网络可能中断。
            <button onClick={() => void loadFiles()}>重试</button>
          </Feedback>
        ) : null}
        {listState === "ready" && files.length === 0 ? (
          <div className="panel empty-state">
            <span className="empty-icon">
              <DocumentIcon />
            </span>
            <h3>还没有文献。</h3>
            <p>从第一份 PDF 开始，建立自己的文献库。</p>
            <a href="#pdf-file">选择并上传文献</a>
          </div>
        ) : null}
        {listState === "ready" && files.length > 0 ? (
          <ul className="panel file-list" aria-label="上传的文献">
            {files.map((file) => (
              <li className="file-row" key={file.id}>
                <div className="file-identity">
                  <span className="file-icon">
                    <DocumentIcon />
                  </span>
                  <div>
                    <span className="file-name">{file.filename}</span>
                    <p className="file-size">
                      <span>{formatFileSize(file.size_bytes)}</span>
                      {" · "}
                      <span>
                        {file.page_count === null
                          ? "页数待确认"
                          : `${file.page_count} 页`}
                      </span>
                    </p>
                  </div>
                </div>
                <div className="file-meta">
                  <StatusBadge status={file.status} />
                  <time dateTime={file.created_at}>
                    {new Date(file.created_at).toLocaleString("zh-CN")}
                  </time>
                </div>
                <div className="file-actions">
                  <button
                    ref={(element) => {
                      if (element) fileButtons.current.set(file.id, element);
                      else fileButtons.current.delete(file.id);
                    }}
                    disabled={Boolean(busyFiles[file.id])}
                    onClick={() => void onPreview({ file })}
                  >
                    {busyFiles[file.id] === "preview" ? "正在预览。" : "预览"}
                  </button>
                  <button
                    disabled={Boolean(busyFiles[file.id])}
                    onClick={() => void onDownload(file)}
                  >
                    {busyFiles[file.id] === "download" ? "正在下载。" : "下载"}
                  </button>
                  <button
                    className="button-delete"
                    disabled={Boolean(busyFiles[file.id])}
                    onClick={(event) => {
                      deleteTrigger.current = event.currentTarget;
                      setDeleteError("");
                      setDeleteTarget(file);
                    }}
                  >
                    删除
                  </button>
                </div>
              </li>
            ))}
          </ul>
        ) : null}
      </section>
      {deleteTarget ? (
        <DeleteConfirmation
          filename={deleteTarget.filename}
          busy={deleting}
          error={deleteError}
          onCancel={() => {
            if (deleteLock.current) return;
            setDeleteTarget(null);
            window.setTimeout(
              () =>
                (deleteTrigger.current?.isConnected
                  ? deleteTrigger.current
                  : listHeading.current
                )?.focus(),
              0,
            );
          }}
          onConfirm={() => void confirmDelete()}
        />
      ) : null}
    </div>
  );
}
