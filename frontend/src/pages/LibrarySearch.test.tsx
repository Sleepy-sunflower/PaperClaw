import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { LibraryPage } from "./LibraryPage";

const pdf = vi.hoisted(() => ({
  getPage: vi.fn(),
  destroy: vi.fn(),
  cancel: vi.fn(),
}));
vi.mock("pdfjs-dist", () => ({
  GlobalWorkerOptions: {},
  getDocument: () => ({
    promise: Promise.resolve({ numPages: 2, getPage: pdf.getPage }),
    destroy: pdf.destroy,
  }),
}));

const filename = 'paper "<b>original</b>".pdf';
const excerpt = "Second page <i>from the PDF</i> & more.";
const hit = {
  file_id: "source-file",
  paper_id: "source-paper",
  chunk_id: "source-chunk",
  filename,
  page: 2,
  excerpt,
};
const orderedHits = [3, 1, 2, 5, 4].map((page) => ({
  ...hit,
  chunk_id: "chunk-" + page,
  filename: "source-" + page + ".pdf",
  page,
  excerpt: "Topic " + page,
  cosine_similarity: 0.87653,
}));
const authorization = { Authorization: "Bearer reader-token" };
const oldFile = {
  id: "old-file",
  filename: "old.pdf",
  size_bytes: 10,
  page_count: 2,
  created_at: "2026-11-11T00:00:00+00:00",
  status: "已可检索",
};

function json(data: unknown, status = 200): Response {
  return Response.json({ data }, { status });
}

function original(): Response {
  return new Response("%PDF-1.7", {
    headers: { "Content-Type": "application/pdf" },
  });
}

function openLibrary(
  handleRequest: (url: string, options?: RequestInit) => Promise<Response>,
) {
  const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
    if (url === "/api/v1/sessions/current") return json({ username: "reader" });
    if (url === "/api/v1/paper-files") return json([oldFile]);
    return handleRequest(url, options);
  });
  vi.stubGlobal("fetch", fetcher);
  render(
    <MemoryRouter initialEntries={["/library"]}>
      <LibraryPage />
    </MemoryRouter>,
  );
  return fetcher;
}

async function submit(user: ReturnType<typeof userEvent.setup>, query: string) {
  const input = await screen.findByRole("searchbox", { name: "查询内容" });
  await user.clear(input);
  await user.type(input, query);
  await user.click(screen.getByRole("button", { name: "检索" }));
}

beforeEach(() => {
  localStorage.setItem("paperclaw.token", "reader-token");
  vi.stubGlobal(
    "URL",
    Object.assign(class extends URL {}, {
      createObjectURL: vi
        .fn()
        .mockReturnValueOnce("blob:first")
        .mockReturnValue("blob:next"),
      revokeObjectURL: vi.fn(),
    }),
  );
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
    setTransform: vi.fn(),
  } as unknown as CanvasRenderingContext2D);
  pdf.destroy.mockResolvedValue(undefined);
  pdf.getPage.mockResolvedValue({
    getViewport: () => ({ width: 600, height: 800 }),
    render: () => ({ promise: Promise.resolve(), cancel: pdf.cancel }),
  });
});

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  vi.clearAllMocks();
});

test("Scenario: Empty and failed searches have distinct feedback", async () => {
  const user = userEvent.setup();
  let finishFirstSearch!: (response: Response) => void;
  const searches = vi
    .fn()
    .mockImplementationOnce(
      () =>
        new Promise<Response>((resolve) => {
          finishFirstSearch = resolve;
        }),
    )
    .mockResolvedValueOnce(json(null, 503))
    .mockRejectedValueOnce(new TypeError("offline"))
    .mockResolvedValueOnce(json([hit]));
  const fetcher = openLibrary(searches);

  await submit(user, "none");
  expect(await screen.findByText("正在检索本地片段。")).toBeTruthy();
  expect(fetcher).toHaveBeenCalledWith("/api/v1/search?q=none&mode=vector", {
    headers: authorization,
    signal: expect.any(AbortSignal),
  });
  await act(async () => finishFirstSearch(json([])));
  expect(await screen.findByText("没有找到相关本地片段。")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();

  await submit(user, "service failure");
  expect((await screen.findByRole("alert")).textContent).toContain(
    "嵌入服务暂不可用",
  );
  expect(screen.queryByText("没有找到相关本地片段。")).toBeNull();
  expect(screen.queryByText("正在检索本地片段。")).toBeNull();
  await user.click(screen.getByRole("button", { name: "重试检索" }));
  expect((await screen.findByRole("alert")).textContent).toContain(
    "网络或服务",
  );

  await user.selectOptions(
    screen.getByRole("combobox", { name: "检索方式" }),
    "keyword",
  );
  await submit(user, "a & b");
  expect(fetcher).toHaveBeenCalledWith(
    "/api/v1/search?q=a+%26+b&mode=keyword",
    {
      headers: authorization,
      signal: expect.any(AbortSignal),
    },
  );
  const results = await screen.findByRole("list", { name: "检索结果" });
  expect(within(results).getByText(filename)).toBeTruthy();
  expect(results.querySelector("blockquote")?.textContent).toBe(excerpt);
  expect(results.querySelector("b, i")).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("Scenario: A stale response cannot replace a newer query", async () => {
  const user = userEvent.setup();
  let finishOldSearch!: (response: Response) => void;
  const requests = vi
    .fn()
    .mockImplementationOnce(
      () =>
        new Promise<Response>((resolve) => {
          finishOldSearch = resolve;
        }),
    )
    .mockResolvedValueOnce(
      json([{ ...hit, excerpt: "New query current result" }]),
    );
  openLibrary(requests);
  await submit(user, "old query");
  await screen.findByText("正在检索本地片段。");
  const oldSignal = requests.mock.calls[0][1].signal as AbortSignal;
  await user.selectOptions(
    screen.getByRole("combobox", { name: "检索方式" }),
    "keyword",
  );
  await submit(user, "new query");
  expect(oldSignal.aborted).toBe(true);
  const results = await screen.findByRole("list", { name: "检索结果" });
  const passage = results.querySelector("blockquote");
  const emphasized = () =>
    Array.from(
      passage?.querySelectorAll("strong") ?? [],
      (node) => node.textContent,
    );
  expect(passage?.textContent).toBe("New query current result");
  expect(emphasized()).toEqual(["New", "query"]);
  await act(async () =>
    finishOldSearch(json([{ ...hit, excerpt: "stale result" }])),
  );
  expect(screen.queryByText("stale result")).toBeNull();
  expect(passage?.textContent).toBe("New query current result");
  expect(emphasized()).toEqual(["New", "query"]);
});

test("Scenario: Keyword excerpts bold every literal match", async () => {
  const user = userEvent.setup();
  const text = "光合作用 Newton 100% and NEWTON 1000";
  openLibrary(async () => json([{ ...hit, excerpt: text }]));
  const mode = await screen.findByRole("combobox", { name: "检索方式" });
  await user.selectOptions(mode, "keyword");
  await submit(user, "光合作用 newton 100%");
  const results = await screen.findByRole("list", { name: "检索结果" });
  const passage = results.querySelector("blockquote");
  expect(passage?.textContent).toBe(text);
  expect(
    Array.from(
      passage?.querySelectorAll("strong") ?? [],
      (node) => node.textContent,
    ),
  ).toEqual(["光合作用", "Newton", "100%", "NEWTON"]);
});

test("Scenario: Special characters and overlapping matches preserve the excerpt", async () => {
  const user = userEvent.setup();
  const special = "'<em>' C:\\root .[x]+ ($a)? _ %";
  const text = "banana " + special;
  openLibrary(async () => json([{ ...hit, excerpt: text }]));
  const mode = await screen.findByRole("combobox", { name: "检索方式" });
  await user.selectOptions(mode, "keyword");
  fireEvent.change(screen.getByRole("searchbox", { name: "查询内容" }), {
    target: { value: "ana\u0085" + special },
  });
  await user.click(screen.getByRole("button", { name: "检索" }));
  const results = await screen.findByRole("list", { name: "检索结果" });
  const passage = results.querySelector("blockquote");
  expect(passage?.textContent).toBe(text);
  expect(
    Array.from(
      passage?.querySelectorAll("strong") ?? [],
      (node) => node.textContent,
    ),
  ).toEqual(["anana", ...special.split(" ")]);
  expect(passage?.querySelector("em")).toBeNull();
});

test.each(["vector", "keyword"])(
  "Scenario: Result count defaults to three and can change locally (%s)",
  async (mode) => {
    const user = userEvent.setup();
    const requests = vi
      .fn()
      .mockResolvedValueOnce(json(orderedHits))
      .mockResolvedValueOnce(json(orderedHits.slice(0, 2)));
    openLibrary(requests);
    await user.selectOptions(
      await screen.findByRole("combobox", { name: "检索方式" }),
      mode,
    );
    const count = screen.getByRole<HTMLSelectElement>("combobox", {
      name: "显示条数",
    });
    expect(count.value).toBe("3");
    expect(Array.from(count.options, (option) => option.value)).toEqual([
      "1",
      "2",
      "3",
      "4",
      "5",
    ]);
    await submit(user, "topic");
    const results = await screen.findByRole("list", { name: "检索结果" });
    const filenames = () =>
      within(results)
        .getAllByRole("listitem")
        .map(
          (item) => item.querySelector(".search-source strong")?.textContent,
        );
    expect(filenames()).toEqual(
      orderedHits.slice(0, 3).map((item) => item.filename),
    );
    await user.selectOptions(count, "1");
    expect(filenames()).toEqual([orderedHits[0].filename]);
    await user.selectOptions(count, "5");
    expect(filenames()).toEqual(orderedHits.map((item) => item.filename));
    expect(requests).toHaveBeenCalledTimes(1);

    await submit(user, "other topic");
    const next = await screen.findByRole("list", { name: "检索结果" });
    expect(within(next).getAllByRole("listitem")).toHaveLength(2);
    expect(count.value).toBe("5");
    expect(requests).toHaveBeenCalledTimes(2);
  },
);

test("Scenario: Vector similarity visibility can be toggled", async () => {
  const user = userEvent.setup();
  const requests = vi.fn(async () => json(orderedHits));
  openLibrary(requests);

  await submit(user, "topic");
  const toggle = screen.getByRole<HTMLInputElement>("checkbox", {
    name: "显示余弦相似度",
  });
  const results = await screen.findByRole("list", { name: "检索结果" });
  expect(toggle.checked).toBe(false);
  expect(within(results).queryByText(/余弦相似度/)).toBeNull();
  expect(results.querySelector("blockquote strong")).toBeNull();
  await user.click(toggle);
  expect(within(results).getAllByText("余弦相似度 0.88")).toHaveLength(3);
  await user.click(toggle);
  expect(within(results).queryByText(/余弦相似度/)).toBeNull();
  expect(requests).toHaveBeenCalledTimes(1);

  await user.selectOptions(
    screen.getByRole("combobox", { name: "检索方式" }),
    "keyword",
  );
  await submit(user, "topic");
  const keyword = await screen.findByRole("list", { name: "检索结果" });
  expect(screen.queryByRole("checkbox", { name: "显示余弦相似度" })).toBeNull();
  expect(within(keyword).queryByText(/余弦相似度/)).toBeNull();
});

test("Scenario: Display settings persist across searches on the same page", async () => {
  const user = userEvent.setup();
  const requests = vi
    .fn()
    .mockResolvedValueOnce(json(orderedHits))
    .mockResolvedValueOnce(json(orderedHits.slice(0, 2)))
    .mockResolvedValueOnce(json(orderedHits.slice(0, 1)))
    .mockResolvedValueOnce(json(orderedHits.slice(0, 2)));
  openLibrary(requests);

  await submit(user, "topic");
  await screen.findByRole("list", { name: "检索结果" });
  const count = screen.getByRole<HTMLSelectElement>("combobox", {
    name: "显示条数",
  });
  await user.selectOptions(count, "5");
  await user.click(screen.getByRole("checkbox", { name: "显示余弦相似度" }));
  await submit(user, "other topic");
  const fewer = await screen.findByRole("list", { name: "检索结果" });
  expect(count.value).toBe("5");
  expect(within(fewer).getAllByText("余弦相似度 0.88")).toHaveLength(2);

  const mode = screen.getByRole("combobox", { name: "检索方式" });
  await user.selectOptions(mode, "keyword");
  await submit(user, "topic");
  await screen.findByRole("list", { name: "检索结果" });
  expect(count.value).toBe("5");
  expect(screen.queryByText(/余弦相似度 0\.88/)).toBeNull();
  await user.selectOptions(mode, "vector");
  await submit(user, "topic");
  expect(
    screen.getByRole<HTMLInputElement>("checkbox", { name: "显示余弦相似度" })
      .checked,
  ).toBe(true);
  expect(await screen.findAllByText("余弦相似度 0.88")).toHaveLength(2);
  expect(count.value).toBe("5");
});

test("Scenario: Search result opens the cited page", async () => {
  const user = userEvent.setup();
  const fetcher = openLibrary(async (url) =>
    url.startsWith("/api/v1/search?") ? json([hit]) : original(),
  );

  await submit(user, "second page");
  expect(await screen.findByText("本地片段 · 第 2 页")).toBeTruthy();
  const source = screen.getByRole("button", { name: "查看原文" });
  await user.click(source);
  expect(fetcher).toHaveBeenCalledWith(
    "/api/v1/paper-files/source-file/content",
    {
      headers: authorization,
    },
  );
  const canvas = await screen.findByLabelText(`${filename} 第 2 页`);
  await waitFor(() => expect(canvas.hidden).toBe(false));
  expect(pdf.getPage.mock.calls).toEqual([[2]]);
  expect(screen.getByText("第 2 / 2 页")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "上一页" }));
  await waitFor(() => expect(pdf.getPage).toHaveBeenLastCalledWith(1));
  await user.click(screen.getByRole("button", { name: "关闭预览" }));
  expect(document.activeElement).toBe(source);
  expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:first");
});

test.each([404, 503])(
  "Scenario: A removed source cannot be previewed as a hit (HTTP %s)",
  async (status) => {
    const user = userEvent.setup();
    const sourceRequests = vi
      .fn()
      .mockResolvedValueOnce(json(null, status))
      .mockImplementation(async () => original());
    openLibrary(async (url) => {
      if (url.startsWith("/api/v1/search?")) return json([hit]);
      if (url === "/api/v1/paper-files/old-file/content") return original();
      return sourceRequests();
    });
    await user.click(await screen.findByRole("button", { name: "预览" }));
    await screen.findByLabelText("old.pdf 第 1 页");
    await submit(user, "source");
    await user.click(await screen.findByRole("button", { name: "查看原文" }));
    const error = await screen.findByRole("alert");
    expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
    expect(screen.queryByLabelText("old.pdf 第 1 页")).toBeNull();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:first");
    if (status === 404) {
      expect(error.textContent).toContain("请重新检索");
    } else {
      await user.click(screen.getByRole("button", { name: "重试预览" }));
      expect(await screen.findByLabelText(`${filename} 第 2 页`)).toBeTruthy();
      expect(sourceRequests).toHaveBeenCalledTimes(2);
    }
  },
);
