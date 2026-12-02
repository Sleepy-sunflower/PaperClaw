import { NavLink, Outlet, useMatch } from "react-router-dom";
import { ReaderPage } from "./ReaderPage";

export function ReaderWorkspace(): JSX.Element {
  const asking = Boolean(useMatch({ path: "/reader", end: true }));
  return (
    <div
      className={
        asking
          ? "page reader-workspace reader-workspace-chat"
          : "page reader-workspace"
      }
    >
      <header className="reader-workspace-header">
        <h2>阅读助手</h2>
        <nav aria-label="阅读助手页签" className="reader-tabs">
          <NavLink to="/reader" end>
            提问
          </NavLink>
          <NavLink to="/reader/manage" end>
            助手管理
          </NavLink>
        </nav>
      </header>
      <div className="reader-tab-content" hidden={!asking}>
        <ReaderPage visible={asking} />
      </div>
      <Outlet />
    </div>
  );
}
