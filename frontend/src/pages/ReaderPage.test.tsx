import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ReaderPage } from "./ReaderPage";

vi.mock("./PdfPreview", () => ({
  PdfPreview: ({
    filename,
    initialPage,
  }: {
    filename: string;
    initialPage: number;
  }) => <canvas aria-label={filename + " 第 " + initialPage + " 页"} />,
}));

const headers = { Authorization: "Bearer reader-token" };
const papers = [
  { id: "paper-a", filename: "A.pdf" },
  { id: "paper-b", filename: "B.pdf" },
];
const agents = [
  {
    id: "agent-all",
    name: "阅读助手",
    is_default: true,
    scope_mode: "library",
    paper_ids: [],
  },
  {
    id: "agent-a",
    name: "专题阅读",
    is_default: false,
    scope_mode: "selected",
    paper_ids: ["paper-a", "paper-b"],
  },
];
const sources = [
  {
    source_index: 1,
    chunk_id: "chunk-a",
    paper_id: "paper-a",
    file_id: "file-a",
    filename: "A.pdf",
    page: 2,
    excerpt: "原文 <b>证据</b>",
  },
  {
    source_index: 2,
    chunk_id: "chunk-b",
    paper_id: "paper-b",
    file_id: "file-b",
    filename: "B.pdf",
    page: 4,
    excerpt: "另一个片段",
  },
];
const streamHeaders = { "Content-Type": "text/event-stream" };

function frame(event: string, data: unknown): string {
  return (
    "event: " +
    event +
    "\n" +
    "data: " +
    JSON.stringify({
      code: "ok",
      message: "",
      data,
      request_id: "r",
    }) +
    "\n\n"
  );
}

function answered(text: string, references = sources): Response {
  return new Response(
    frame("sources", references) +
      frame("delta", { text }) +
      frame("done", { outcome: "answered" }),
    { headers: streamHeaders },
  );
}

function start(
  handle: (url: string, options?: RequestInit) => Promise<Response>,
  loadAgents = () => Promise.resolve(Response.json({ data: agents })),
) {
  const mock = vi.fn((url: string, options?: RequestInit) =>
    url === "/api/v1/agents" ? loadAgents() : handle(url, options),
  );
  vi.stubGlobal("fetch", mock);
  const page = render(
    <MemoryRouter>
      <ReaderPage />
    </MemoryRouter>,
  );
  return { page, mock };
}

async function submit(
  user: ReturnType<typeof userEvent.setup>,
  question: string,
) {
  const input = await screen.findByRole("textbox", { name: "问题" });
  await user.clear(input);
  await user.type(input, question);
  await user.click(screen.getByRole("button", { name: "发送" }));
}

beforeEach(() => {
  localStorage.setItem("paperclaw.token", "reader-token");
  vi.stubGlobal(
    "URL",
    Object.assign(class extends URL {}, {
      createObjectURL: vi.fn().mockReturnValue("blob:reference"),
      revokeObjectURL: vi.fn(),
    }),
  );
});

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("Scenario: Reader selects a personal agent and displays its scope; Scenario: Consecutive turns keep their messages and sources separate", async () => {
  const user = userEvent.setup();
  let complete!: (value: Response) => void;
  const { mock } = start(async (url) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    return new Promise<Response>((resolve) => {
      complete = resolve;
    });
  });
  const scope = await screen.findByRole("combobox", { name: "Agent" });
  expect(
    within(scope)
      .getAllByRole("option")
      .map((option) => option.textContent),
  ).toEqual(["阅读助手", "专题阅读"]);
  expect((scope as HTMLSelectElement).value).toBe("agent-all");
  expect(screen.getByText("整个文献库")).toBeTruthy();
  await submit(user, "First");
  expect(await screen.findByText("正在检索并准备回答。")).toBeTruthy();
  expect(mock).toHaveBeenLastCalledWith(
    "/api/v1/questions",
    expect.objectContaining({
      method: "POST",
      headers: { ...headers, "Content-Type": "application/json" },
      body: JSON.stringify({ question: "First", agent_id: "agent-all" }),
    }),
  );
  await act(async () => complete(answered("First answer")));
  await screen.findByText("回答完成。");

  await user.selectOptions(scope, "agent-a");
  await user.click(screen.getByText("2 篇指定文献"));
  expect(screen.getByText("A.pdf")).toBeTruthy();
  expect(screen.getByText("B.pdf")).toBeTruthy();
  await submit(user, "Second");
  expect(mock).toHaveBeenLastCalledWith(
    "/api/v1/questions",
    expect.objectContaining({
      body: JSON.stringify({ question: "Second", agent_id: "agent-a" }),
    }),
  );
  await act(async () => complete(answered("Second answer", [sources[1]])));
  expect(await screen.findByText("Second answer")).toBeTruthy();
  const [first, second] = screen.getAllByRole("region", { name: "回答" });
  expect(within(first).getByText("First answer")).toBeTruthy();
  expect(within(first).getByRole("button", { name: /A.pdf/ })).toBeTruthy();
  expect(within(second).getByText("Second answer")).toBeTruthy();
  expect(within(second).queryByRole("button", { name: /A.pdf/ })).toBeNull();
});

test("Scenario: Reader can retry the agent list", async () => {
  const user = userEvent.setup();
  const list = vi
    .fn()
    .mockResolvedValueOnce(Response.json({}, { status: 503 }))
    .mockResolvedValueOnce(Response.json({ data: agents }));
  const { mock } = start(async () => Response.json({ data: papers }), list);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "Agent 或文献列表没有载入",
  );
  await user.click(screen.getByRole("button", { name: "重试" }));
  expect(await screen.findByRole("option", { name: "专题阅读" })).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(list).toHaveBeenCalledTimes(2);
  expect(mock).toHaveBeenCalledWith(
    "/api/v1/agents",
    expect.objectContaining({ headers }),
  );
});

test("A refresh from a previous tab cannot replace the current Agent list", async () => {
  let finishOld!: (response: Response) => void;
  let oldSignal: AbortSignal | undefined;
  let loads = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, options?: RequestInit) => {
      if (url !== "/api/v1/agents") return Response.json({ data: papers });
      if (++loads === 1) {
        oldSignal = options?.signal ?? undefined;
        return new Promise<Response>((resolve) => {
          finishOld = resolve;
        });
      }
      return Response.json({ data: [{ ...agents[0], name: "刷新后的助手" }] });
    }),
  );
  const reader = (visible: boolean) => (
    <MemoryRouter>
      <ReaderPage visible={visible} />
    </MemoryRouter>
  );
  const page = render(reader(true));
  page.rerender(reader(false));
  expect(oldSignal?.aborted).toBe(true);
  page.rerender(reader(true));
  await screen.findByRole("option", { name: "刷新后的助手" });
  await act(async () => finishOld(Response.json({ data: agents })));
  expect(screen.queryByRole("option", { name: "阅读助手" })).toBeNull();
  expect(screen.getByRole("option", { name: "刷新后的助手" })).toBeTruthy();
});

test("Scenario: Reader keeps no-match distinct from a failed stream", async () => {
  const user = userEvent.setup();
  const requests = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(frame("done", { outcome: "no_match" }), {
        headers: streamHeaders,
      }),
    )
    .mockResolvedValueOnce(
      new Response(
        frame("sources", sources) + frame("delta", { text: "部分回答" }),
        { headers: streamHeaders },
      ),
    )
    .mockResolvedValueOnce(answered("重试成功的回答"));
  const { mock } = start(async (url) =>
    url === "/api/v1/papers" ? Response.json({ data: papers }) : requests(),
  );
  await submit(user, "No match");
  expect(await screen.findByText("资料里没有相关内容")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "agent-a",
  );
  await submit(user, "Interrupted");
  expect(await screen.findByText("已显示的回答未完成。")).toBeTruthy();
  expect(screen.getByText("部分回答")).toBeTruthy();
  expect(screen.getByText("资料里没有相关内容")).toBeTruthy();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "agent-all",
  );
  fireEvent.change(screen.getByRole("textbox", { name: "问题" }), {
    target: { value: "Edited" },
  });
  await user.click(screen.getByRole("button", { name: "重试提问" }));
  expect(await screen.findByText("重试成功的回答")).toBeTruthy();
  expect(screen.queryByText("部分回答")).toBeNull();
  expect(
    (screen.getByRole("textbox", { name: "问题" }) as HTMLTextAreaElement)
      .value,
  ).toBe("Edited");
  expect(screen.getByRole("list", { name: "本地片段" })).toBeTruthy();
  expect(mock).toHaveBeenLastCalledWith(
    "/api/v1/questions",
    expect.objectContaining({
      body: JSON.stringify({ question: "Interrupted", agent_id: "agent-a" }),
    }),
  );
});

test("Empty Agent list offers a link to configuration", async () => {
  start(
    async () => Response.json({ data: papers }),
    async () => Response.json({ data: [] }),
  );
  expect(
    await screen.findByRole("heading", { name: "暂无 Agent" }),
  ).toBeTruthy();
  expect(
    screen.getByRole("link", { name: "新建 Agent" }).getAttribute("href"),
  ).toBe("/reader/manage");
  expect(screen.queryByRole("button", { name: "发送" })).toBeNull();
});

test("An empty selected scope and a deleted Agent offer recovery", async () => {
  const user = userEvent.setup();
  const load = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        data: [
          ...agents,
          {
            id: "empty",
            name: "空范围",
            scope_mode: "selected",
            paper_ids: [],
          },
        ],
      }),
    )
    .mockResolvedValueOnce(Response.json({ data: [agents[0]] }));
  start(
    async (url) =>
      url === "/api/v1/papers"
        ? Response.json({ data: papers })
        : Response.json({}, { status: 404 }),
    load,
  );
  const selector = await screen.findByRole("combobox", { name: "Agent" });
  await user.selectOptions(selector, "empty");
  expect(screen.getByRole("link", { name: "重新绑定文献" })).toBeTruthy();
  expect(
    (screen.getByRole("button", { name: "发送" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  await user.selectOptions(selector, "agent-a");
  await submit(user, "Question for a deleted agent");
  expect((await screen.findByRole("alert")).textContent).toContain(
    "所选 Agent 已不可用",
  );
  await screen.findByRole("option", { name: "阅读助手" });
  expect(
    (
      (await screen.findByRole("combobox", {
        name: "Agent",
      })) as HTMLSelectElement
    ).value,
  ).toBe("agent-all");
});

test("Scenario: Reader renders streamed content as text and cancels on exit", async () => {
  const user = userEvent.setup();
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  let signal!: AbortSignal;
  const stream = new ReadableStream<Uint8Array>({
    start(value) {
      controller = value;
    },
  });
  const { page, mock } = start(async (url, options) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    signal = options!.signal!;
    signal.addEventListener("abort", () => controller.error(signal.reason));
    return new Response(stream, { headers: streamHeaders });
  });
  await submit(user, "Question");
  const content = "<i>中文</i>";
  const bytes = new TextEncoder().encode(
    frame("sources", sources) + frame("delta", { text: content }),
  );
  await act(async () => {
    for (let offset = 0; offset < bytes.length; offset += 2) {
      controller.enqueue(bytes.slice(offset, offset + 2));
    }
  });
  const answer = await screen.findByRole("region", { name: "回答" });
  expect(within(answer).getByText(content)).toBeTruthy();
  expect(answer.querySelector("i")).toBeNull();
  expect(within(answer).getByText("正在回答。")).toBeTruthy();
  fireEvent.submit(screen.getByRole("form", { name: "提问" }));
  expect(
    mock.mock.calls.filter(([url]) => url === "/api/v1/questions"),
  ).toHaveLength(1);
  page.unmount();
  expect(signal.aborted).toBe(true);
});

test("Scenario: Reader citations open the corresponding PDF page", async () => {
  const user = userEvent.setup();
  const { mock } = start(async (url) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    if (url === "/api/v1/questions") return answered("Answer [1]");
    return new Response("%PDF", {
      headers: { "Content-Type": "application/pdf" },
    });
  });
  await submit(user, "Question");
  const list = await screen.findByRole("list", { name: "本地片段" });
  await user.click(within(list).getByRole("button", { name: /A.pdf/ }));
  expect(within(list).getByText("原文 <b>证据</b>")).toBeTruthy();
  expect(list.querySelector("blockquote b")).toBeNull();
  const open = within(list).getByRole("button", { name: "查看 PDF 第 2 页" });
  await user.click(open);
  expect(await screen.findByLabelText("A.pdf 第 2 页")).toBeTruthy();
  expect(mock).toHaveBeenLastCalledWith(
    "/api/v1/paper-files/file-a/content",
    expect.objectContaining({ headers }),
  );
  await user.click(screen.getByRole("button", { name: "关闭预览" }));
  expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
  expect(document.activeElement).toBe(open);
  expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:reference");
});

test("Scenario: Reader clears a preview if the cited file disappears", async () => {
  const user = userEvent.setup();
  start(async (url) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    if (url === "/api/v1/questions") return answered("Answer [1][2]");
    if (url.includes("file-b")) return new Response(null, { status: 404 });
    return new Response("%PDF");
  });
  await submit(user, "Question");
  const list = await screen.findByRole("list", { name: "本地片段" });
  await user.click(within(list).getByRole("button", { name: /A.pdf/ }));
  await user.click(
    within(list).getByRole("button", { name: "查看 PDF 第 2 页" }),
  );
  await screen.findByLabelText("A.pdf 第 2 页");
  await user.click(within(list).getByRole("button", { name: /B.pdf/ }));
  await user.click(
    within(list).getByRole("button", { name: "查看 PDF 第 4 页" }),
  );
  expect((await screen.findByRole("alert")).textContent).toContain(
    "原件可能已删除",
  );
  expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
  expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:reference");
});

test("Scenario: Enter sends once and composition remains safe", async () => {
  const user = userEvent.setup();
  const { mock } = start(async (url) =>
    url === "/api/v1/papers"
      ? Response.json({ data: papers })
      : new Promise<Response>(() => {}),
  );
  const input = (await screen.findByRole("textbox", {
    name: "问题",
  })) as HTMLTextAreaElement;
  await user.type(input, "Question{Shift>}{Enter}{/Shift}第二行");
  expect(input.value).toBe("Question\n第二行");
  fireEvent.compositionStart(input);
  fireEvent.keyDown(input, { key: "Enter", isComposing: true });
  expect(
    mock.mock.calls.filter(([url]) => url === "/api/v1/questions"),
  ).toHaveLength(0);
  fireEvent.compositionEnd(input);
  await user.keyboard("{Enter}{Enter}");
  const questions = mock.mock.calls.filter(
    ([url]) => url === "/api/v1/questions",
  );
  expect(questions).toHaveLength(1);
  expect(JSON.parse(questions[0][1]?.body as string)).toEqual({
    question: "Question\n第二行",
    agent_id: "agent-all",
  });
  expect(input.value).toBe("");
});

test("Scenario: Citation opens and collapses its own excerpt", async () => {
  const user = userEvent.setup();
  let count = 0;
  const { mock } = start(async (url) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    count += 1;
    return answered("Reply [1]", [
      { ...sources[0], excerpt: `Local excerpt <b>${count}</b>` },
    ]);
  });
  await submit(user, "First question");
  await screen.findByText("Reply [1]");
  await submit(user, "Second question");
  const replies = await screen.findAllByText("Reply [1]");
  expect(replies).toHaveLength(2);
  const [first, second] = screen.getAllByRole("region", { name: "回答" });
  const toggle = within(second).getByRole("button", { name: /A.pdf/ });
  expect(toggle.getAttribute("aria-expanded")).toBe("false");
  toggle.focus();
  await user.keyboard("{Enter}");
  expect(toggle.getAttribute("aria-expanded")).toBe("true");
  expect(within(second).getByText("Local excerpt <b>2</b>")).toBeTruthy();
  expect(within(first).queryByText("Local excerpt <b>1</b>")).toBeNull();
  expect(second.querySelector("blockquote b")).toBeNull();
  await user.click(toggle);
  expect(toggle.getAttribute("aria-expanded")).toBe("false");
  expect(within(second).queryByText("Local excerpt <b>2</b>")).toBeNull();
  expect(
    mock.mock.calls.filter(([url]) => url.includes("/paper-files/")),
  ).toHaveLength(0);
});
