import {
  act,
  cleanup,
  render,
  screen,
  waitFor,
  within,
  fireEvent,
} from "@testing-library/react";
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

  test("Scenario: Library lists all upload states; Scenario: Scan a library containing all processing states", async () => {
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
    expect(screen.getAllByText("1.2 KB")).toHaveLength(4);
    expect(screen.getAllByText("页数待确认")).toHaveLength(3);
    expect(screen.getByText("2 页")).toBeTruthy();
    expect(screen.queryByText("还没有文献。")).toBeNull();
    for (const name of ["预览", "下载", "删除"])
      expect(screen.getAllByRole("button", { name })).toHaveLength(4);
    expect(screen.getByText("PDF · 最大 20 MiB")).toBeTruthy();
    expect(screen.queryByText(/字节/)).toBeNull();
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

  test("Scenario: Library lists all upload states; Scenario: Failed list can recover visibly", async () => {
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
    expect(screen.queryByRole("alert")).toBeNull();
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
      expect(
        screen.getByRole("region", { name: "处理任务" }).textContent,
      ).toContain("待处理"),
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

describe("frontend presentation file interactions", () => {
  beforeEach(() => {
    localStorage.setItem("paperclaw.token", "token-1");
    class MockURL extends URL {
      static createObjectURL = vi.fn(() => "blob:presentation");
      static revokeObjectURL = vi.fn();
    }
    vi.stubGlobal("URL", MockURL);
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  });
  afterEach(() => {
    cleanup();
    localStorage.clear();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  test("Scenario: Long filename remains readable and inert", async () => {
    const name = "a".repeat(180) + '\"<b>safe</b>zzzz.pdf';
    expect(name.length).toBe(200);
    vi.stubGlobal("fetch", respondToSessionAndList([file("a", name)]));
    renderLibrary();
    expect(await screen.findByText(name)).toBeTruthy();
    expect(document.querySelector("b")).toBeNull();
    for (const action of ["预览", "下载", "删除"])
      expect(screen.getByRole("button", { name: action })).toBeTruthy();
  });

  test("Scenario: Loading and empty library have clear next steps", async () => {
    let resolveList!: (response: Response) => void;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/sessions/current"))
          return json({ username: "reader-one" });
        return new Promise<Response>((resolve) => {
          resolveList = resolve;
        });
      }),
    );
    renderLibrary();
    expect(await screen.findByText("正在读取文件列表。")).toBeTruthy();
    expect(screen.queryByText("还没有文献。")).toBeNull();
    await act(async () => resolveList(json([])));
    expect(await screen.findByText("还没有文献。")).toBeTruthy();
    expect(screen.getByRole("link", { name: "选择并上传文献" })).toBeTruthy();
    expect(screen.queryByText("正在读取文件列表。")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  test.each(["预览", "下载"])(
    "Scenario: Repeated action is blocked while its request is pending (%s)",
    async (action) => {
      const user = userEvent.setup();
      let resolveContent!: (response: Response) => void;
      let contentCalls = 0;
      vi.stubGlobal(
        "fetch",
        vi.fn(async (url: string) => {
          if (url.endsWith("/sessions/current"))
            return json({ username: "reader-one" });
          if (url.endsWith("/paper-files"))
            return json([file("a", "first.pdf"), file("b", "second.pdf")]);
          contentCalls += 1;
          return new Promise<Response>((resolve) => {
            resolveContent = resolve;
          });
        }),
      );
      renderLibrary();
      const first = (await screen.findByText("first.pdf")).closest("li")!;
      const second = screen.getByText("second.pdf").closest("li")!;
      await user.click(within(first).getByRole("button", { name: action }));
      const busy = within(first).getByRole("button", {
        name: `正在${action}。`,
      }) as HTMLButtonElement;
      expect(busy.disabled).toBe(true);
      await user.click(busy);
      expect(contentCalls).toBe(1);
      expect(
        (
          within(second).getByRole("button", {
            name: action,
          }) as HTMLButtonElement
        ).disabled,
      ).toBe(false);
      await act(async () =>
        resolveContent(new Response(new Blob(["%PDF-test"]))),
      );
      await waitFor(() =>
        expect(
          (
            within(first).getByRole("button", {
              name: action,
            }) as HTMLButtonElement
          ).disabled,
        ).toBe(false),
      );
    },
  );

  test("Scenario: Repeated action is blocked while its request is pending (upload)", async () => {
    const user = userEvent.setup();
    let resolveUpload!: (response: Response) => void;
    let uploads = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url.endsWith("/sessions/current"))
          return json({ username: "reader-one" });
        if (init?.method === "POST") {
          uploads += 1;
          return new Promise<Response>((resolve) => {
            resolveUpload = resolve;
          });
        }
        return json([]);
      }),
    );
    renderLibrary();
    await screen.findByText("还没有文献。");
    await user.upload(
      screen.getByLabelText("选择 PDF 文件"),
      new File(["%PDF-test"], "a.pdf", { type: "application/pdf" }),
    );
    await user.click(screen.getByRole("button", { name: "上传" }));
    fireEvent.submit(screen.getByRole("form", { name: "上传" }));
    expect(uploads).toBe(1);
    expect(
      (screen.getByRole("button", { name: "正在上传。" }) as HTMLButtonElement)
        .disabled,
    ).toBe(true);
    await act(async () => resolveUpload(json(null, 503)));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(
      (screen.getByRole("button", { name: "上传" }) as HTMLButtonElement)
        .disabled,
    ).toBe(false);
  });

  test("Scenario: Cancel deletion using the keyboard (cancel event and focus)", async () => {
    const user = userEvent.setup();
    const fetchMock = respondToSessionAndList([file("a", "keep.pdf")]);
    vi.stubGlobal("fetch", fetchMock);
    renderLibrary();
    await screen.findByText("keep.pdf");
    const trigger = screen.getByRole("button", { name: "删除" });
    trigger.focus();
    await user.keyboard("{Enter}");
    const dialog = screen.getByRole("alertdialog");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: "取消" }),
    );
    await user.keyboard("{Tab}");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: "确认删除" }),
    );
    await user.keyboard("{Tab}");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: "取消" }),
    );
    await user.keyboard("{Shift>}{Tab}{/Shift}");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: "确认删除" }),
    );
    fireEvent(dialog, new Event("cancel", { cancelable: true }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).toBeNull());
    await waitFor(() => expect(document.activeElement).toBe(trigger));
    expect(fetchMock).not.toHaveBeenCalledWith(
      expect.anything(),
      expect.objectContaining({ method: "DELETE" }),
    );
  });

  test("Scenario: Delete failure retains a usable confirmation; Scenario: Repeated action is blocked while its request is pending (delete)", async () => {
    const user = userEvent.setup();
    let resolveDeletion!: (response: Response) => void;
    let deleteCalls = 0;
    let deleted = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url.endsWith("/sessions/current"))
          return json({ username: "reader-one" });
        if (init?.method === "DELETE") {
          deleteCalls += 1;
          return new Promise<Response>((resolve) => {
            resolveDeletion = resolve;
          });
        }
        return json(deleted ? [] : [file("a", "keep.pdf")]);
      }),
    );
    renderLibrary();
    await screen.findByText("keep.pdf");
    await user.click(screen.getByRole("button", { name: "删除" }));
    await user.click(screen.getByRole("button", { name: "确认删除" }));
    await user.click(screen.getByRole("button", { name: "正在删除。" }));
    expect(deleteCalls).toBe(1);
    expect(document.activeElement).toBe(screen.getByRole("alertdialog"));
    await act(async () => resolveDeletion(json(null, 503)));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(document.activeElement).toBe(
      screen.getByRole("button", { name: "取消" }),
    );
    expect(screen.getByText("keep.pdf")).toBeTruthy();
    expect(
      (screen.getByRole("button", { name: "确认删除" }) as HTMLButtonElement)
        .disabled,
    ).toBe(false);
    await user.click(screen.getByRole("button", { name: "确认删除" }));
    deleted = true;
    await act(async () => resolveDeletion(json(null)));
    await waitFor(() => expect(screen.queryByText("keep.pdf")).toBeNull());
    await waitFor(() =>
      expect(document.activeElement).toBe(
        screen.getByRole("heading", { name: "我的文献" }),
      ),
    );
    expect(deleteCalls).toBe(2);
  });

  test("Scenario: Failed PDF preview offers recovery (new request clears old preview and stale response)", async () => {
    const user = userEvent.setup();
    let resolveFirst!: (response: Response) => void;
    let failSecond = false;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url.endsWith("/sessions/current"))
          return json({ username: "reader-one" });
        if (url.endsWith("/paper-files"))
          return json([file("a", "first.pdf"), file("b", "second.pdf")]);
        if (url.includes("/a/content"))
          return new Promise<Response>((resolve) => {
            resolveFirst = resolve;
          });
        return failSecond
          ? json(null, 503)
          : new Response(new Blob(["%PDF-second"]));
      }),
    );
    renderLibrary();
    const first = (await screen.findByText("first.pdf")).closest("li")!;
    const second = screen.getByText("second.pdf").closest("li")!;
    await user.click(within(first).getByRole("button", { name: "预览" }));
    await user.click(within(second).getByRole("button", { name: "预览" }));
    expect(
      await screen.findByRole("img", { name: "second.pdf 预览" }),
    ).toBeTruthy();
    await act(async () => resolveFirst(new Response(new Blob(["%PDF-first"]))));
    expect(screen.queryByRole("img", { name: "first.pdf 预览" })).toBeNull();
    expect(URL.createObjectURL).toHaveBeenCalledOnce();
    failSecond = true;
    await user.click(within(second).getByRole("button", { name: "预览" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:presentation");
    failSecond = false;
    await user.click(screen.getByRole("button", { name: "重试预览" }));
    expect(
      await screen.findByRole("img", { name: "second.pdf 预览" }),
    ).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
    await user.click(screen.getByRole("button", { name: "关闭预览" }));
    expect(document.activeElement).toBe(
      within(second).getByRole("button", { name: "预览" }),
    );
  });
});
