import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { clearToken, readToken } from "../auth";
import { DocumentIcon, Feedback } from "../components/Presentation";

export function ReaderPage(): JSX.Element {
  const token = readToken();
  const navigate = useNavigate();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!token) {
      return;
    }
    let cancelled = false;
    fetch("/api/v1/sessions/current", {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((response) => {
        if (cancelled) {
          return;
        }
        if (response.status === 401) {
          clearToken();
          navigate("/login");
          return;
        }
        if (!response.ok) {
          setFailed(true);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setFailed(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [token, navigate]);

  if (!token) {
    return <Navigate to="/login" replace />;
  }
  if (failed) {
    return (
      <Feedback error>
        阅读助手没有载入。可能是网络中断。刷新页面再试。
      </Feedback>
    );
  }
  return (
    <div className="page">
      <header className="page-header">
        <div>
          <span className="eyebrow muted">在阅读中，找到自己的理解</span>
          <h2>阅读助手</h2>
          <p>从原文出发，让每个问题有据可循。</p>
        </div>
      </header>
      <section
        className="panel empty-state reader-empty"
        aria-label="阅读助手状态"
      >
        <span className="empty-icon">
          <DocumentIcon />
        </span>
        <h3>还没有提问。</h3>
        <p>提问功能尚未开放。你可以先在文献库整理和预览文献。</p>
        <Link to="/library">返回文献库 →</Link>
      </section>
    </div>
  );
}
