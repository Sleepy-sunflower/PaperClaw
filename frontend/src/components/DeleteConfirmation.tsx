import { useEffect, useRef } from "react";

export function DeleteConfirmation({
  filename,
  busy,
  error,
  onCancel,
  onConfirm,
  subject = "文献",
  description,
}: {
  filename: string;
  busy: boolean;
  error: string;
  onCancel: () => void;
  onConfirm: () => void;
  subject?: string;
  description?: string;
}): JSX.Element {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const confirmRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const dialog = dialogRef.current!;
    dialog.showModal();
    cancelRef.current?.focus();
    return () => dialog.close();
  }, []);
  useEffect(() => {
    if (busy) dialogRef.current?.focus();
    else cancelRef.current?.focus();
  }, [busy]);
  return (
    <dialog
      ref={dialogRef}
      className="confirmation"
      tabIndex={-1}
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="delete-title"
      aria-describedby="delete-description"
      onKeyDown={(event) => {
        if (event.key !== "Tab") return;
        if (busy) {
          event.preventDefault();
          return;
        }
        const cancel = cancelRef.current;
        const confirm = confirmRef.current;
        if (event.shiftKey && document.activeElement === cancel) {
          event.preventDefault();
          confirm?.focus();
        } else if (!event.shiftKey && document.activeElement === confirm) {
          event.preventDefault();
          cancel?.focus();
        }
      }}
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onCancel();
      }}
    >
      <span className="eyebrow danger-text">删除{subject}</span>
      <h2 id="delete-title">确认永久删除？</h2>
      <p id="delete-description">
        {description ??
          `永久删除「${filename}」及服务端的文献和片段？已下载到设备的副本不会删除。`}
      </p>
      {error ? (
        <p className="feedback feedback-error" role="alert">
          {error}
        </p>
      ) : null}
      <div className="dialog-actions">
        <button ref={cancelRef} disabled={busy} onClick={onCancel}>
          取消
        </button>
        <button
          ref={confirmRef}
          className="button-danger"
          disabled={busy}
          onClick={onConfirm}
        >
          {busy ? "正在删除。" : "确认删除"}
        </button>
      </div>
    </dialog>
  );
}
