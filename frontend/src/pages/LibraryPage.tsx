import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { clearToken, readToken } from "../auth";
import { PdfPreview } from "./PdfPreview";

type PaperFile = {
  id: string;
  filename: string;
  size_bytes: number;
  page_count: number | null;
  created_at: string;
  status: string;
};
type TaskData = { status: string; log: string[] };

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
  const [busyFileId, setBusyFileId] = useState<string | null>(null);
  const [preview, setPreview] = useState<{
    filename: string;
    url: string;
  } | null>(null);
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

  async function onUpload(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!token) return;
    const input = event.currentTarget.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement | null;
    const picked = input?.files?.[0];
    if (!picked) return;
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
    }
  }

  async function fetchOriginal(file: PaperFile): Promise<Blob> {
    const response = await fetch(`/api/v1/paper-files/${file.id}/content`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (response.status === 401) {
      clearToken();
      navigate("/login");
      throw new Error("session ended");
    }
    if (!response.ok) throw new Error("original unavailable");
    return response.blob();
  }

  async function onPreview(file: PaperFile): Promise<void> {
    setFileError("");
    setBusyFileId(file.id);
    try {
      const blob = await fetchOriginal(file);
      setPreview({ filename: file.filename, url: URL.createObjectURL(blob) });
    } catch {
      setFileError("预览没有载入。网络或文件可能暂时不可用。请重试。");
    } finally {
      setBusyFileId(null);
    }
  }

  async function onDownload(file: PaperFile): Promise<void> {
    setFileError("");
    setBusyFileId(file.id);
    try {
      const blob = await fetchOriginal(file);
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
    } finally {
      setBusyFileId(null);
    }
  }

  async function confirmDelete(): Promise<void> {
    if (!deleteTarget || !token) return;
    const file = deleteTarget;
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
      setDeleteTarget(null);
      void loadFiles();
    } catch {
      setFileError("删除没有成功。网络或服务可能暂时不可用。请重试。");
      setPollVersion((previous) => previous + 1);
    } finally {
      deletingIds.current.delete(file.id);
      setDeleting(false);
    }
  }

  if (!token) return <Navigate to="/login" replace />;
  if (failed) return <p>文献列表没有载入。可能是网络中断。刷新页面再试。</p>;
  if (!username) return <p>正在读取你的文献。</p>;
  return (
    <>
      <p>{username}</p>
      <form aria-label="上传" onSubmit={onUpload}>
        <input type="file" name="file" accept="application/pdf" />
        <button type="submit">上传</button>
      </form>
      {statuses.length > 0 ? (
        <pre>{[...statuses, ...log].join("\n")}</pre>
      ) : null}
      {error ? <p>{error}</p> : null}
      {fileError ? <p role="alert">{fileError}</p> : null}
      {listState === "loading" ? <p>正在读取文件列表。</p> : null}
      {listState === "error" ? (
        <p>
          文件列表没有载入。网络可能中断。
          <button onClick={() => void loadFiles()}>重试</button>
        </p>
      ) : null}
      {listState === "ready" && files.length === 0 ? <p>还没有文献。</p> : null}
      {listState === "ready" && files.length > 0 ? (
        <ul>
          {files.map((file) => (
            <li key={file.id}>
              <span>{file.filename}</span>
              {" · "}
              <span>{file.size_bytes} 字节</span>
              {" · "}
              <span>
                {file.page_count === null
                  ? "页数待确认"
                  : `${file.page_count} 页`}
              </span>
              {" · "}
              <span>{new Date(file.created_at).toLocaleString("zh-CN")}</span>
              {" · "}
              <span>{file.status}</span>{" "}
              <button
                disabled={busyFileId === file.id}
                onClick={() => void onPreview(file)}
              >
                预览
              </button>{" "}
              <button
                disabled={busyFileId === file.id}
                onClick={() => void onDownload(file)}
              >
                下载
              </button>{" "}
              <button onClick={() => setDeleteTarget(file)}>删除</button>
            </li>
          ))}
        </ul>
      ) : null}
      {preview ? (
        <section aria-label="PDF 预览">
          <button onClick={() => setPreview(null)}>关闭预览</button>
          <PdfPreview filename={preview.filename} url={preview.url} />
        </section>
      ) : null}
      {deleteTarget ? (
        <div role="alertdialog" aria-label="确认删除">
          <p>
            永久删除「{deleteTarget.filename}
            」及服务端的文献和片段？已下载到设备的副本不会删除。
          </p>
          <button disabled={deleting} onClick={() => setDeleteTarget(null)}>
            取消
          </button>
          <button disabled={deleting} onClick={() => void confirmDelete()}>
            {deleting ? "正在删除。" : "确认删除"}
          </button>
        </div>
      ) : null}
    </>
  );
}
