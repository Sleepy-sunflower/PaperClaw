import { useEffect, useState } from "react";
import {
  NavLink,
  Navigate,
  Outlet,
  useMatch,
  useNavigate,
} from "react-router-dom";
import { clearToken, readToken } from "./auth";
import { DocumentIcon } from "./components/Presentation";

const SESSION_TIMEOUT_MS = 10000;

export function Shell(): JSX.Element {
  const navigate = useNavigate();
  const asking = useMatch({ path: "/reader", end: true });
  const [error, setError] = useState("");
  const [username, setUsername] = useState<string | null>(null);
  const token = readToken();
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
          if (!cancelled) setError("用户信息没有载入。刷新页面再试。");
          return;
        }
        const body = (await response.json()) as { data: { username: string } };
        if (!cancelled) setUsername(body.data.username);
      })
      .catch(() => {
        if (!cancelled) setError("用户信息没有载入。刷新页面再试。");
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      cancelled = true;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [token, navigate]);
  if (!token) {
    return <Navigate to="/login" replace />;
  }

  async function onLogout(): Promise<void> {
    setError("");
    try {
      const response = await fetch("/api/v1/sessions/current", {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.status !== 200 && response.status !== 401) {
        setError("登出没有成功。网络可能中断。留在此页再试。");
        return;
      }
    } catch {
      setError("登出没有成功。网络可能中断。留在此页再试。");
      return;
    }
    clearToken();
    navigate("/login");
  }

  return (
    <div className={asking ? "workspace workspace-conversation" : "workspace"}>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <DocumentIcon />
          </span>
          <div>
            <h1>文献引路</h1>
            <p>让阅读有所依据</p>
          </div>
        </div>
        <p className="nav-label">我的工作区</p>
        <nav aria-label="主导航" className="main-navigation">
          <NavLink to="/library">
            <span aria-hidden="true">▤</span>文献库
          </NavLink>
          <NavLink to="/reader" aria-current="location">
            <span aria-hidden="true">◷</span>阅读助手
          </NavLink>
        </nav>
        <div className="sidebar-footer">
          {username ? <span className="user-label">{username}</span> : null}
          <button className="button-quiet" type="button" onClick={onLogout}>
            登出
          </button>
          {error ? (
            <p className="feedback feedback-error" role="alert">
              {error}
            </p>
          ) : null}
        </div>
      </aside>
      <main id="main-content" className="main-content" tabIndex={0}>
        <Outlet />
      </main>
    </div>
  );
}
