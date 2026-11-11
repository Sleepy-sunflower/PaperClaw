import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { LibraryPage } from "./LibraryPage";

vi.mock("./PdfPreview", () => ({
  PdfPreview: ({ filename, url }: { filename: string; url: string }) => (
    <div role="img" aria-label={`${filename} 预览`} data-url={url} />
  ),
}));

type FileRow = {
  id: string;
  filename: string;
  size_bytes: number;
  page_count: number | null;
  created_at: string;
  status: string;
};

function file(
  id: string,
  filename: string,
  status = "已可检索",
  page_count: number | null = 2,
): FileRow {
  return {
    id,
    filename,
    status,
    page_count,
    size_bytes: 1234,
    created_at: "2026-11-10T00:00:00+00:00",
  };
}

function json(data: unknown, status = 200): Response {
  return new Response(
    JSON.stringify({ code: "ok", message: "", data, request_id: "r" }),
    {
      status,
      headers: { "Content-Type": "application/json" },
    },
  );
}

function renderLibrary(): void {
  render(
    <MemoryRouter initialEntries={["/library"]}>
      <LibraryPage />
    </MemoryRouter>,
  );
}

function respondToSessionAndList(rows: FileRow[]) {
  return vi.fn(async (url: string) => {
    if (String(url).endsWith("/api/v1/sessions/current"))
      return json({ username: "reader-one" });
    if (String(url).endsWith("/api/v1/paper-files")) return json(rows);
    return json(null);
  });
}

describe("paper file management", () => {
  beforeEach(() => {
    cleanup();
    localStorage.clear();
    localStorage.setItem("paperclaw.token", "token-1");
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  test("Scenario: Library lists all upload states", async () => {
    const rows = [
      file("a", "pending.pdf", "待处理", null),
      file("b", "working.pdf", "处理中", null),
      file("c", "ready.pdf", "已可检索", 2),
      file("d", "failed.pdf", "失败", null),
    ];
    vi.stubGlobal("fetch", respondToSessionAndList(rows));
    renderLibrary();
    expect(await screen.findByText("pending.pdf")).toBeTruthy();
    for (const row of rows) {
      expect(screen.getByText(row.filename)).toBeTruthy();
      expect(screen.getByText(row.status)).toBeTruthy();
    }
    expect(screen.getAllByText("1234 字节")).toHaveLength(4);
    expect(screen.getAllByText("页数待确认")).toHaveLength(3);
    expect(screen.getByText("2 页")).toBeTruthy();
    expect(screen.queryByText("还没有文献。")).toBeNull();
  });

  test("Scenario: Empty file library", async () => {
    vi.stubGlobal("fetch", respondToSessionAndList([]));
    renderLibrary();
    expect(await screen.findByText("还没有文献。")).toBeTruthy();
    expect(screen.queryByText("正在读取文件列表。")).toBeNull();
  });

  test("Scenario: Filename remains text", async () => {
    const odd = 'paper"<b>secret</b>.pdf';
    vi.stubGlobal("fetch", respondToSessionAndList([file("a", odd)]));
    renderLibrary();
    expect(await screen.findByText(odd)).toBeTruthy();
    expect(document.querySelector("b")).toBeNull();
  });

  test("Scenario: Library lists all upload states; a failed list can retry", async () => {
    const user = userEvent.setup();
    let listCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (String(url).endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        listCalls += 1;
        if (listCalls === 1) throw new TypeError("network");
        return json([file("a", "recovered.pdf")]);
      }),
    );
    renderLibrary();
    expect(await screen.findByText(/文件列表没有载入/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "重试" }));
    expect(await screen.findByText("recovered.pdf")).toBeTruthy();
  });

  test("Scenario: Library lists all upload states; upload refreshes the file list", async () => {
    const user = userEvent.setup();
    let uploaded = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        if (path.endsWith("/api/v1/papers") && init?.method === "POST") {
          uploaded = true;
          return json({ task_id: "new-id", status: "待处理" }, 202);
        }
        if (path.endsWith("/api/v1/paper-files")) {
          return json(
            uploaded ? [file("new-id", "new.pdf", "待处理", null)] : [],
          );
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          return json({ task_id: "new-id", status: "待处理", log: [] });
        }
        return json(null);
      }),
    );
    renderLibrary();
    expect(await screen.findByText("还没有文献。")).toBeTruthy();
    const input = document.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement;
    await user.upload(
      input,
      new File(["%PDF-test"], "new.pdf", { type: "application/pdf" }),
    );
    await user.click(screen.getByRole("button", { name: "上传" }));
    expect(await screen.findByText("new.pdf")).toBeTruthy();
    expect(screen.queryByText("还没有文献。")).toBeNull();
    await waitFor(() =>
      expect(document.querySelector("pre")?.textContent).toContain("待处理"),
    );
  });

  test("Scenario: Preview an uploaded PDF", async () => {
    const user = userEvent.setup();
    const createUrl = vi.fn(() => "blob:private-preview");
    const revokeUrl = vi.fn();
    class MockURL extends URL {
      static createObjectURL = createUrl;
      static revokeObjectURL = revokeUrl;
    }
    vi.stubGlobal("URL", MockURL);
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      const path = String(url);
      if (path.endsWith("/api/v1/sessions/current"))
        return json({ username: "reader-one" });
      if (path.endsWith("/api/v1/paper-files"))
        return json([file("a", "preview.pdf")]);
      if (path.endsWith("/content")) {
        expect(init?.headers).toEqual({ Authorization: "Bearer token-1" });
        return new Response(
          new Blob(["%PDF-private"], { type: "application/pdf" }),
          { status: 200 },
        );
      }
      return json(null);
    });
    vi.stubGlobal("fetch", fetchMock);
    renderLibrary();
    expect(await screen.findByText("preview.pdf")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "预览" }));
    const rendered = await screen.findByRole("img", {
      name: "preview.pdf 预览",
    });
    expect(rendered.getAttribute("data-url")).toBe("blob:private-preview");
    expect(createUrl).toHaveBeenCalledOnce();
    await user.click(screen.getByRole("button", { name: "关闭预览" }));
    await waitFor(() =>
      expect(revokeUrl).toHaveBeenCalledWith("blob:private-preview"),
    );
  });

  test("Scenario: Download preserves the original file", async () => {
    const user = userEvent.setup();
    const createUrl = vi.fn(() => "blob:private-download");
    const revokeUrl = vi.fn();
    class MockURL extends URL {
      static createObjectURL = createUrl;
      static revokeObjectURL = revokeUrl;
    }
    vi.stubGlobal("URL", MockURL);
    let clickedName = "";
    let clickedUrl = "";
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      clickedName = this.download;
      clickedUrl = this.href;
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        if (path.endsWith("/api/v1/paper-files"))
          return json([file("a", "original.pdf")]);
        if (path.endsWith("/content")) {
          expect(init?.headers).toEqual({ Authorization: "Bearer token-1" });
          return new Response(new Blob(["%PDF-original"]), { status: 200 });
        }
        return json(null);
      }),
    );
    renderLibrary();
    expect(await screen.findByText("original.pdf")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "下载" }));
    expect(clickedName).toBe("original.pdf");
    expect(clickedUrl).toBe("blob:private-download");
    await waitFor(
      () => expect(revokeUrl).toHaveBeenCalledWith("blob:private-download"),
      { timeout: 2000 },
    );
  });

  test("Scenario: Preview an uploaded PDF; failed preview can retry", async () => {
    const user = userEvent.setup();
    let contentCalls = 0;
    class MockURL extends URL {
      static createObjectURL = vi.fn(() => "blob:retry-preview");
      static revokeObjectURL = vi.fn();
    }
    vi.stubGlobal("URL", MockURL);
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        if (path.endsWith("/api/v1/paper-files"))
          return json([file("a", "retry.pdf")]);
        if (path.endsWith("/content")) {
          contentCalls += 1;
          return contentCalls === 1
            ? json(null, 503)
            : new Response(new Blob(["%PDF-retry"]));
        }
        return json(null);
      }),
    );
    renderLibrary();
    expect(await screen.findByText("retry.pdf")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "预览" }));
    expect(await screen.findByRole("alert")).toHaveProperty(
      "textContent",
      "预览没有载入。网络或文件可能暂时不可用。请重试。",
    );
    await user.click(screen.getByRole("button", { name: "预览" }));
    expect(
      await screen.findByRole("img", { name: "retry.pdf 预览" }),
    ).toBeTruthy();
  });

  test("Scenario: Cancel or fail a deletion", async () => {
    const user = userEvent.setup();
    let deleteCalls = 0;
    let deleted = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        if (path.endsWith("/api/v1/paper-files") && !init?.method) {
          return json(deleted ? [] : [file("a", "delete-me.pdf")]);
        }
        if (
          path.endsWith("/api/v1/paper-files/a") &&
          init?.method === "DELETE"
        ) {
          expect(init.headers).toEqual({ Authorization: "Bearer token-1" });
          deleteCalls += 1;
          if (deleteCalls === 1) return json(null, 503);
          deleted = true;
          return json(null);
        }
        return json(null);
      }),
    );
    renderLibrary();
    expect(await screen.findByText("delete-me.pdf")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "删除" }));
    expect(screen.getByRole("alertdialog").textContent).toContain("永久删除");
    await user.click(screen.getByRole("button", { name: "取消" }));
    expect(deleteCalls).toBe(0);
    expect(screen.getByText("delete-me.pdf")).toBeTruthy();

    await user.click(screen.getByRole("button", { name: "删除" }));
    await user.click(screen.getByRole("button", { name: "确认删除" }));
    expect(await screen.findByRole("alert")).toHaveProperty(
      "textContent",
      "删除没有成功。网络或服务可能暂时不可用。请重试。",
    );
    expect(screen.getByText("delete-me.pdf")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "确认删除" }));
    await waitFor(() => expect(screen.queryByText("delete-me.pdf")).toBeNull());
    expect(deleteCalls).toBe(2);
  });

  test("Scenario: Delete while processing; stale polling does not show an error", async () => {
    const user = userEvent.setup();
    let uploaded = false;
    let deleted = false;
    let resolveTask: ((response: Response) => void) | null = null;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const path = String(url);
        if (path.endsWith("/api/v1/sessions/current"))
          return json({ username: "reader-one" });
        if (path.endsWith("/api/v1/papers") && init?.method === "POST") {
          uploaded = true;
          return json({ task_id: "working-id", status: "待处理" }, 202);
        }
        if (path.endsWith("/api/v1/paper-files") && !init?.method) {
          return json(
            uploaded && !deleted
              ? [file("working-id", "working.pdf", "处理中", null)]
              : [],
          );
        }
        if (path.includes("/api/v1/paper-tasks/")) {
          return new Promise<Response>((resolve) => {
            resolveTask = resolve;
          });
        }
        if (
          path.endsWith("/api/v1/paper-files/working-id") &&
          init?.method === "DELETE"
        ) {
          deleted = true;
          return json(null);
        }
        return json(null);
      }),
    );
    renderLibrary();
    expect(await screen.findByText("还没有文献。")).toBeTruthy();
    const input = document.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement;
    await user.upload(
      input,
      new File(["%PDF-work"], "working.pdf", { type: "application/pdf" }),
    );
    await user.click(screen.getByRole("button", { name: "上传" }));
    expect(await screen.findByText("working.pdf")).toBeTruthy();
    await waitFor(() => expect(resolveTask).not.toBeNull());
    await user.click(screen.getByRole("button", { name: "删除" }));
    await user.click(screen.getByRole("button", { name: "确认删除" }));
    await waitFor(() => expect(screen.queryByText("working.pdf")).toBeNull());
    (resolveTask as unknown as (response: Response) => void)(json(null, 404));
    await waitFor(() =>
      expect(screen.queryByText(/任务状态没有读到/)).toBeNull(),
    );
  });
});
