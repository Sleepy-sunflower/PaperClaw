import {
  act,
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { LibraryPage, SESSION_TIMEOUT_MS } from "./LibraryPage";

function jsonResponse(data: unknown, status = 200): Response {
  return new Response(
    JSON.stringify({ code: "ok", message: "", data, request_id: "r" }),
    { status, headers: { "Content-Type": "application/json" } },
  );
}

function fileRow(id: string, filename: string) {
  return {
    id,
    filename,
    size_bytes: 100,
    page_count: 1,
    created_at: "2026-11-10T00:00:00+00:00",
    status: "已可检索",
  };
}

function renderLibrary(): ReturnType<typeof render> {
  return render(
    <MemoryRouter initialEntries={["/library"]}>
      <LibraryPage />
    </MemoryRouter>,
  );
}

async function uploadFile(
  user: ReturnType<typeof userEvent.setup>,
  name: string,
): Promise<void> {
  const fileInput = document.querySelector(
    'input[type="file"]',
  ) as HTMLInputElement;
  const file = new File(["%PDF-1.4 in-memory"], name, {
    type: "application/pdf",
  });
  await user.upload(fileInput, file);
  await user.click(screen.getByRole("button", { name: "上传" }));
}

describe("paper ingest library", () => {
  beforeEach(() => {
    cleanup();
    localStorage.clear();
    localStorage.setItem("paperclaw.token", "token-1");
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  test("Scenario: Library shows the task log", async () => {
    const user = userEvent.setup();
    let taskCalls = 0;
    let ready = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current")) {
          return jsonResponse({ username: "reader-one" });
        }
        if (init?.method === "POST" && path.endsWith("/api/v1/papers")) {
          return jsonResponse({ task_id: "t1", status: "待处理" }, 202);
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          taskCalls += 1;
          if (taskCalls === 1) {
            return jsonResponse({
              task_id: "t1",
              status: "处理中",
              log: ["抽字", "切块"],
            });
          }
          ready = true;
          return jsonResponse({
            task_id: "t1",
            status: "已可检索",
            log: ["抽字", "切块", "嵌入", "写入"],
          });
        }
        if (path.endsWith("/api/v1/paper-files")) {
          return jsonResponse(ready ? [fileRow("t1", "paper.pdf")] : []);
        }
        return jsonResponse(null);
      }),
    );

    renderLibrary();
    expect(await screen.findByRole("heading", { name: "文献库" })).toBeTruthy();
    await uploadFile(user, "paper.pdf");
    await user.click(screen.getByText("查看处理详情"));

    await waitFor(
      () => {
        const text =
          screen.getByRole("region", { name: "处理任务" }).textContent ?? "";
        for (const word of ["已可检索", "抽字", "切块", "嵌入", "写入"]) {
          expect(text).toContain(word);
        }
        expect(text.trim()).not.toBe("");
      },
      { timeout: 3000 },
    );
  });

  test("Scenario: Skipped intermediate status does not stall the page", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current")) {
          return jsonResponse({ username: "reader-one" });
        }
        if (init?.method === "POST" && path.endsWith("/api/v1/papers")) {
          return jsonResponse({ task_id: "t1", status: "待处理" }, 202);
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          return jsonResponse({
            task_id: "t1",
            status: "已可检索",
            log: ["抽字", "切块", "嵌入", "写入"],
          });
        }
        if (path.endsWith("/api/v1/paper-files")) {
          return jsonResponse([fileRow("t1", "fast-paper.pdf")]);
        }
        return jsonResponse(null);
      }),
    );

    renderLibrary();
    expect(await screen.findByRole("heading", { name: "文献库" })).toBeTruthy();
    await uploadFile(user, "fast-paper.pdf");
    await user.click(screen.getByText("查看处理详情"));

    await waitFor(
      () => {
        const text =
          screen.getByRole("region", { name: "处理任务" }).textContent ?? "";
        for (const word of ["已可检索", "抽字", "切块", "嵌入", "写入"]) {
          expect(text).toContain(word);
        }
        expect(text.trim()).not.toBe("");
      },
      { timeout: 3000 },
    );
    expect(
      await screen.findByText("fast-paper.pdf", {}, { timeout: 3000 }),
    ).toBeTruthy();
  });

  test("Scenario: Library shows the uploaded filename", async () => {
    const user = userEvent.setup();
    let ready = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current")) {
          return jsonResponse({ username: "reader-one" });
        }
        if (init?.method === "POST" && path.endsWith("/api/v1/papers")) {
          return jsonResponse({ task_id: "t1", status: "待处理" }, 202);
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          ready = true;
          return jsonResponse({
            task_id: "t1",
            status: "已可检索",
            log: ["抽字", "切块", "嵌入", "写入"],
          });
        }
        if (path.endsWith("/api/v1/paper-files")) {
          return jsonResponse(ready ? [fileRow("t1", "my-paper.pdf")] : []);
        }
        return jsonResponse(null);
      }),
    );

    renderLibrary();
    expect(await screen.findByRole("heading", { name: "文献库" })).toBeTruthy();
    expect(screen.getByText("还没有文献。")).toBeTruthy();
    await uploadFile(user, "my-paper.pdf");

    expect(
      await screen.findByText("my-paper.pdf", {}, { timeout: 3000 }),
    ).toBeTruthy();
    await waitFor(() => expect(screen.queryByText("还没有文献。")).toBeNull(), {
      timeout: 3000,
    });
  });

  test("Scenario: Filename is shown as text", async () => {
    const user = userEvent.setup();
    const odd = 'weird"<b>name</b>.pdf';
    let ready = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current")) {
          return jsonResponse({ username: "reader-one" });
        }
        if (init?.method === "POST" && path.endsWith("/api/v1/papers")) {
          return jsonResponse({ task_id: "t1", status: "待处理" }, 202);
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          ready = true;
          return jsonResponse({
            task_id: "t1",
            status: "已可检索",
            log: ["写入"],
          });
        }
        if (path.endsWith("/api/v1/paper-files")) {
          return jsonResponse(ready ? [fileRow("t1", odd)] : []);
        }
        return jsonResponse(null);
      }),
    );

    renderLibrary();
    expect(await screen.findByRole("heading", { name: "文献库" })).toBeTruthy();
    await uploadFile(user, odd);

    await waitFor(
      () => {
        const item = within(
          screen.getByRole("list", { name: "上传的文献" }),
        ).getByText(odd);
        expect(item.textContent).toBe(odd);
      },
      { timeout: 3000 },
    );
    expect(document.querySelector("b")).toBeNull();
  });

  test("Scenario: Library shows an error when the session read times out", async () => {
    vi.useFakeTimers();
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url: string, init?: RequestInit) =>
          new Promise<Response>((_resolve, reject) => {
            init?.signal?.addEventListener("abort", () =>
              reject(new DOMException("Aborted", "AbortError")),
            );
          }),
      ),
    );

    renderLibrary();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(SESSION_TIMEOUT_MS);
    });

    expect(
      screen.getByText("文献列表没有载入。可能是网络中断。刷新页面再试。"),
    ).toBeTruthy();
    expect(screen.queryByText("正在读取你的文献。")).toBeNull();
  });

  test("Scenario: Collapsing task details keeps status live", async () => {
    const user = userEvent.setup();
    let completed = false;
    let uploads = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url.endsWith("/sessions/current"))
          return jsonResponse({ username: "reader-one" });
        if (init?.method === "POST") {
          uploads += 1;
          return jsonResponse({ task_id: "t1", status: "待处理" }, 202);
        }
        if (url.includes("/paper-tasks/"))
          return jsonResponse({
            task_id: "t1",
            status: completed ? "已可检索" : "处理中",
            log: completed ? ["抽字", "切块", "嵌入", "写入"] : ["抽字"],
          });
        return jsonResponse(completed ? [fileRow("t1", "a.pdf")] : []);
      }),
    );
    renderLibrary();
    await screen.findByRole("heading", { name: "文献库" });
    await uploadFile(user, "a.pdf");
    const task = screen.getByRole("region", { name: "处理任务" });
    const toggle = within(task).getByText("查看处理详情");
    expect(toggle.closest("details")?.open).toBe(false);
    await user.click(toggle);
    expect(toggle.closest("details")?.open).toBe(true);
    expect(
      within(task).getByRole("list", { name: "处理步骤" }).textContent,
    ).toContain("抽字");
    await user.click(toggle);
    completed = true;
    await waitFor(
      () =>
        expect(
          within(task).getByRole("status", { name: "当前处理状态" })
            .textContent,
        ).toBe("已可检索"),
      { timeout: 3000 },
    );
    expect(toggle.closest("details")?.open).toBe(false);
    await user.click(toggle);
    const steps = within(task).getByRole("list", { name: "处理步骤" });
    for (const step of ["抽字", "切块", "嵌入", "写入"])
      expect(within(steps).getByText(step)).toBeTruthy();
    expect(uploads).toBe(1);
    expect(task.textContent).not.toContain("%");
    expect(await screen.findByText("a.pdf")).toBeTruthy();
  });
});
