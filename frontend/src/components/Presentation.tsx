import type { ReactNode } from "react";

export function DocumentIcon(): JSX.Element {
  return (
    <svg
      width="24"
      height="28"
      viewBox="0 0 24 28"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M5 1.5h9l5 5v18a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-21a2 2 0 0 1 2-2Z"
        stroke="currentColor"
        strokeWidth="1.5"
      />
      <path
        d="M14 2v6h5M7 14h8M7 18h8M7 22h5"
        stroke="currentColor"
        strokeWidth="1.5"
      />
    </svg>
  );
}

export function StatusBadge({ status }: { status: string }): JSX.Element {
  const tone =
    status === "已可检索"
      ? "ready"
      : status === "失败"
        ? "failed"
        : status === "处理中"
          ? "working"
          : "pending";
  return (
    <span className={`status-badge status-${tone}`}>
      <span className="status-dot" aria-hidden="true" />
      {status}
    </span>
  );
}

export function Feedback({
  children,
  error = false,
}: {
  children: ReactNode;
  error?: boolean;
}): JSX.Element {
  return (
    <div
      className={`feedback${error ? " feedback-error" : ""}`}
      role={error ? "alert" : "status"}
    >
      {children}
    </div>
  );
}
