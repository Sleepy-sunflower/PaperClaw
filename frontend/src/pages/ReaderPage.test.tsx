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

function answered(
  text: string,
  references = sources,
  keywords?: string[],
): Response {
  return new Response(
    frame("sources", references) +
      frame("delta", { text }) +
      frame("done", { outcome: "answered", keywords }),
    { headers: streamHeaders },
  );
}

function controlledAnswer() {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const stream = new ReadableStream<Uint8Array>({
    start(value) {
      controller = value;
    },
  });
  return {
    response: new Response(stream, { headers: streamHeaders }),
    async push(event: string, data: unknown) {
      await act(async () =>
        controller.enqueue(new TextEncoder().encode(frame(event, data))),
      );
    },
  };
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

test("Scenario: Reader keeps no-match distinct from a failed stream; Scenario: An interrupted Markdown answer stays readable", async () => {
  const user = userEvent.setup();
  const retry = controlledAnswer();
  const requests = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        frame("done", { outcome: "no_match", keywords: ["missing"] }),
        {
          headers: streamHeaders,
        },
      ),
    )
    .mockResolvedValueOnce(
      new Response(
        frame("sources", sources) +
          frame("delta", { text: "```txt\n部分回答" }),
        { headers: streamHeaders },
      ),
    )
    .mockResolvedValueOnce(retry.response);
  const { mock } = start(async (url) =>
    url === "/api/v1/papers" ? Response.json({ data: papers }) : requests(),
  );
  await submit(user, "No match");
  expect(await screen.findByText("资料里没有相关内容")).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  await user.click(screen.getByRole("button", { name: "0 篇文献" }));
  expect(screen.getByText("无参考文献")).toBeTruthy();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "agent-a",
  );
  await submit(user, "Interrupted");
  expect(await screen.findByText("已显示的回答未完成。")).toBeTruthy();
  expect(screen.getByText("部分回答")).toBeTruthy();
  expect(screen.getByText("资料里没有相关内容")).toBeTruthy();
  const failed = within(screen.getAllByRole("region", { name: "回答" })[1]);
  expect(failed.queryByRole("button", { name: /个关键词/ })).toBeNull();
  expect(failed.getByRole("list", { name: "本地片段" })).toBeTruthy();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "agent-all",
  );
  fireEvent.change(screen.getByRole("textbox", { name: "问题" }), {
    target: { value: "Edited" },
  });
  await user.click(screen.getByRole("button", { name: "重试提问" }));
  await retry.push("sources", [sources[0]]);
  expect(failed.getByText("正在检索并准备回答。")).toBeTruthy();
  expect(failed.queryByRole("region", { name: "回答出处" })).toBeNull();
  await retry.push("delta", { text: "重试成功的回答" });
  await retry.push("done", { outcome: "answered", keywords: [] });
  expect(await screen.findByText("重试成功的回答")).toBeTruthy();
  expect(screen.queryByText("部分回答")).toBeNull();
  const retriedTerms = screen.getByRole("button", { name: "0 个关键词" });
  retriedTerms.focus();
  await user.keyboard("{Enter}");
  expect(screen.getByText("检索词：未使用关键词")).toBeTruthy();
  expect(screen.getByText("无参考文献")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "1 个片段" }));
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

test("Scenario: In-flight sources appear only after the turn ends; Scenario: Markdown remains readable across streamed deltas", async () => {
  const user = userEvent.setup();
  const stream = controlledAnswer();
  const answers = [answered("第一轮", sources, ["示例"]), stream.response];
  start(async (url) =>
    url.endsWith("/papers")
      ? Response.json({ data: papers })
      : answers.shift()!,
  );
  await submit(user, "一");
  await user.click(await screen.findByRole("button", { name: "2 篇文献" }));
  await submit(user, "二");
  const [first, second] = screen.getAllByRole("region", { name: "回答" });
  const reply = within(second);
  await stream.push("sources", sources);
  expect(reply.getByText("正在检索并准备回答。")).toBeTruthy();
  expect(reply.queryByRole("region", { name: "回答出处" })).toBeNull();
  await stream.push("delta", { text: "# 结论\n\n**强化" });
  expect(reply.getByRole("heading", { level: 4, name: "结论" })).toBeTruthy();
  expect(reply.getByText(/强化/)).toBeTruthy();
  expect(reply.queryByRole("region", { name: "回答出处" })).toBeNull();
  expect(within(first).getByRole("list", { name: "文献列表" })).toBeTruthy();
  await stream.push("delta", {
    text: "学习** [1]，[1, 2]。\n\n- *目标*\n- `reward`\n\n1. 评估\n\n> 原因\n\n```txt\n  a\n    b\n```",
  });
  expect(reply.getByText("强化学习").tagName).toBe("STRONG");
  expect(reply.getByText("目标").tagName).toBe("EM");
  expect(reply.getByText("reward").tagName).toBe("CODE");
  expect(second.querySelector(".reader-answer ul > li")?.textContent).toBe(
    "目标",
  );
  expect(second.querySelector(".reader-answer ol > li")?.textContent).toBe(
    "评估",
  );
  expect(second.querySelector("blockquote")?.textContent).toContain("原因");
  expect(second.querySelector("pre code")?.textContent).toBe("  a\n    b\n");
  expect(second.textContent).toContain("[1]，[1, 2]");
  expect(reply.queryByRole("region", { name: "回答出处" })).toBeNull();
  await stream.push("done", { outcome: "answered", keywords: ["学习"] });
  expect(reply.getAllByRole("heading", { name: "参考资料" })).toHaveLength(1);
  const references = reply.getByRole("region", { name: "回答出处" });
  for (const button of within(references).getAllByRole("button")) {
    expect(button.getAttribute("aria-expanded")).toBe("false");
  }
  await user.click(reply.getByRole("button", { name: "2 个片段" }));
  expect(reply.getAllByText("已引用")).toHaveLength(2);
  expect(within(first).getByRole("list", { name: "文献列表" })).toBeTruthy();
});

test("Scenario: Only answer prose receives safe formatting", async () => {
  const user = userEvent.setup();
  const source = {
    ...sources[0],
    filename: "**研究**.pdf",
    excerpt: "*逐字* <i>原文</i>",
  };
  const { mock } = start(async (url) =>
    url.endsWith("/papers")
      ? Response.json({ data: papers })
      : answered(
          "**证据** [1]\n\n<i>字面文字</i>\n\n[论文](https://example.org/paper) [邮箱](mailto:test@example.org) [站内](/reader) ![配图](https://example.org/picture.png)",
          [source],
          [],
        ),
  );
  await submit(user, "**逐字提问**");
  expect(screen.getByText("**逐字提问**").tagName).toBe("P");
  const answer = screen.getByRole("region", { name: "回答" });
  const reply = within(answer);
  expect(reply.getByText("<i>字面文字</i>")).toBeTruthy();
  expect(answer.querySelector("i, img")).toBeNull();
  expect(reply.getAllByRole("link")).toHaveLength(1);
  expect(reply.getByRole("link", { name: "论文" }).getAttribute("href")).toBe(
    "https://example.org/paper",
  );
  for (const label of ["邮箱", "站内", "配图"])
    expect(answer.textContent).toContain(label);
  await user.click(reply.getByRole("button", { name: "1 个片段" }));
  await user.click(reply.getByRole("button", { name: /\*\*研究\*\*\.pdf/ }));
  expect(reply.getByText(source.excerpt)).toBeTruthy();
  expect(answer.querySelector("blockquote em, blockquote i")).toBeNull();
  expect(mock.mock.calls.every(([url]) => url.startsWith("/api/"))).toBe(true);
});

test("Scenario: Reader citations open the corresponding PDF page", async () => {
  const user = userEvent.setup();
  const { mock } = start(async (url) => {
    if (url === "/api/v1/papers") return Response.json({ data: papers });
    if (url === "/api/v1/questions")
      return answered("Answer [1]", sources, ["gravity"]);
    return new Response("%PDF", {
      headers: { "Content-Type": "application/pdf" },
    });
  });
  await submit(user, "Question");
  await user.click(await screen.findByRole("button", { name: "2 个片段" }));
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
  await user.keyboard("{Enter}");
  await screen.findByLabelText("A.pdf 第 2 页");
  await user.click(screen.getByRole("button", { name: "2 篇文献" }));
  expect(URL.revokeObjectURL).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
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

test("Scenario: Suggestions follow the selected agent and refresh outside the form", async () => {
  const user = userEvent.setup();
  const three = ["总结文章", "研究方法", "主要结论"];
  const longTemplate =
    "请比较不同实验采用的方法、数据和评估指标，并解释文章的局限。";
  const five = [...three, "实验设计", longTemplate];
  let refreshed = false;
  const { page } = start(
    async () => Response.json({ data: papers }),
    async () =>
      Response.json({
        data: [
          { ...agents[0], question_templates: three },
          { ...agents[1], question_templates: refreshed ? five : [] },
        ],
      }),
  );
  const field = await screen.findByRole("textbox", { name: "问题" });
  function checkTemplates(expected: string[]) {
    const group = screen.getByRole("group", { name: "问题模板" });
    const form = screen.getByRole("form", { name: "提问" });
    expect(
      group.compareDocumentPosition(form) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(form.contains(group)).toBe(false);
    expect(
      within(group)
        .getAllByRole("button")
        .map((button) => button.textContent),
    ).toEqual(expected);
  }
  checkTemplates(three);
  await user.type(field, "原草稿");
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "agent-a",
  );
  expect(screen.queryByRole("group", { name: "问题模板" })).toBeNull();
  page.rerender(
    <MemoryRouter>
      <ReaderPage visible={false} />
    </MemoryRouter>,
  );
  refreshed = true;
  page.rerender(
    <MemoryRouter>
      <ReaderPage />
    </MemoryRouter>,
  );
  const last = await screen.findByRole("button", { name: longTemplate });
  checkTemplates(five);
  expect(
    (screen.getByRole("textbox", { name: "问题" }) as HTMLTextAreaElement)
      .value,
  ).toBe("原草稿");
  expect(last.title).toBe(longTemplate);
  last.focus();
  await user.keyboard("{Enter}");
  expect((document.activeElement as HTMLTextAreaElement).value).toBe(
    "原草稿\n" + longTemplate,
  );
});

test("Scenario: Applying a template is editable and preserves input", async () => {
  const user = userEvent.setup();
  const { mock } = start(
    async (url) =>
      url.endsWith("/papers")
        ? Response.json({ data: papers })
        : answered("答复"),
    async () =>
      Response.json({
        data: [{ ...agents[0], question_templates: ["总结文章", "主要结论"] }],
      }),
  );
  const field = (await screen.findByRole("textbox", {
    name: "问题",
  })) as HTMLTextAreaElement;
  screen.getByRole("button", { name: "总结文章" }).focus();
  await user.keyboard("{Enter}");
  expect(field.value).toBe("总结文章");
  expect(document.activeElement).toBe(field);
  await user.click(screen.getByRole("button", { name: "主要结论" }));
  expect(field.value).toBe("总结文章\n主要结论");
  const longDraft = "字".repeat(999);
  fireEvent.change(field, { target: { value: longDraft } });
  await user.click(screen.getByRole("button", { name: "总结文章" }));
  expect(field.value).toBe(longDraft);
  expect(screen.getByText(/加入模板后问题超过/)).toBeTruthy();
  const questions = () =>
    mock.mock.calls.filter(([url]) => url === "/api/v1/questions");
  expect(questions()).toHaveLength(0);
  await user.clear(field);
  await user.click(screen.getByRole("button", { name: "总结文章" }));
  await user.keyboard("的方法{Enter}");
  await screen.findByText("答复");
  expect(questions()).toHaveLength(1);
  expect(JSON.parse(questions()[0][1]!.body as string)).toEqual({
    agent_id: "agent-all",
    question: "总结文章的方法",
  });
});

test("Scenario: Counts match visible details; Scenario: Only the selected reference detail is visible", async () => {
  const user = userEvent.setup();
  const terms = ["强化学习", "reinforcement learning", "RL"];
  const references = [
    { ...sources[0], cosine_similarity: 0.876, matched_keywords: ["RL"] },
    { ...sources[1], filename: "A.pdf", cosine_similarity: 0.714 },
    {
      ...sources[0],
      chunk_id: "third",
      source_index: 3,
      page: 7,
      matched_keywords: ["强化学习", "reinforcement learning"],
    },
  ];
  let index = 0;
  const { mock } = start(async (url) => {
    if (url.endsWith("/papers")) return Response.json({ data: papers });
    if (index++ === 0) return answered("回答 [1]", references, terms);
    return new Response(
      frame("done", { outcome: "no_match", keywords: ["missing", "absent"] }),
      { headers: streamHeaders },
    );
  });
  await submit(user, "一");
  const heading = await screen.findByRole("heading", { name: "参考资料" });
  const summary = heading.nextElementSibling as HTMLElement;
  expect(summary.textContent).toBe("参考了：2 篇文献 · 3 个片段 · 3 个关键词");
  const [documents, passages, keywords] = [
    "2 篇文献",
    "3 个片段",
    "3 个关键词",
  ].map((name) => within(summary).getByRole("button", { name }));
  expect(within(summary).getAllByRole("button")).toHaveLength(3);
  const details = summary.nextElementSibling as HTMLElement;
  for (const button of [documents, passages, keywords]) {
    expect(button.tabIndex).toBe(0);
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(button.getAttribute("aria-controls")).toBe(details.id);
  }
  expect(details.hidden).toBe(true);
  const count = mock.mock.calls.length;
  await user.click(documents);
  expect(
    within(details)
      .getAllByRole("listitem")
      .map((li) => li.textContent),
  ).toEqual(["A.pdf", "A.pdf"]);
  await user.tab();
  expect(document.activeElement).toBe(passages);
  await user.keyboard("{Enter}");
  expect(within(details).queryByRole("list", { name: "文献列表" })).toBeNull();
  const items = within(details).getAllByRole("listitem");
  expect(items.map((li) => li.textContent)).toEqual([
    "[1] A.pdf · 第 2 页已引用余弦相似度 0.88关键词 RL",
    "[2] A.pdf · 第 4 页余弦相似度 0.71",
    "[3] A.pdf · 第 7 页关键词 强化学习 · reinforcement learning",
  ]);
  await user.tab();
  expect(document.activeElement).toBe(keywords);
  await user.keyboard(" ");
  expect(details.textContent).toBe(
    "检索词：强化学习 · reinforcement learning · RL",
  );
  expect(within(details).queryByRole("list")).toBeNull();
  await user.click(keywords);
  expect(details.hidden).toBe(true);
  expect(mock.mock.calls.length).toBe(count);

  await user.click(documents);
  await submit(user, "二");
  const second = within(screen.getAllByRole("region", { name: "回答" })[1]);
  expect(
    second.getByRole("heading", { name: "参考资料" }).nextElementSibling
      ?.textContent,
  ).toBe("参考了：0 篇文献 · 0 个片段 · 2 个关键词");
  await user.click(second.getByRole("button", { name: "0 个片段" }));
  expect(second.getByText("无参考片段")).toBeTruthy();
  await user.click(second.getByRole("button", { name: "2 个关键词" }));
  expect(second.getByText("检索词：missing · absent")).toBeTruthy();
  expect(documents.getAttribute("aria-expanded")).toBe("true");
  expect(within(details).getAllByRole("listitem")).toHaveLength(2);
  expect(mock.mock.calls.length).toBe(count + 1);
});

test("Switching away from passages cancels a pending PDF and ignores its late response", async () => {
  const user = userEvent.setup();
  let finish!: (response: Response) => void;
  let signal!: AbortSignal;
  start(async (url, options) => {
    if (url.endsWith("/papers")) return Response.json({ data: papers });
    if (url.endsWith("/questions"))
      return answered("回答 [1]", sources, ["gravity"]);
    signal = options!.signal!;
    return new Promise<Response>((resolve) => {
      finish = resolve;
    });
  });
  await submit(user, "问题");
  await user.click(await screen.findByRole("button", { name: "2 个片段" }));
  await user.click(screen.getByRole("button", { name: /A.pdf/ }));
  await user.click(screen.getByRole("button", { name: "查看 PDF 第 2 页" }));
  await user.click(screen.getByRole("button", { name: "1 个关键词" }));
  expect(signal.aborted).toBe(true);
  await act(async () => finish(new Response("%PDF")));
  expect(URL.createObjectURL).not.toHaveBeenCalled();
  expect(screen.queryByRole("region", { name: "PDF 预览" })).toBeNull();
  expect(screen.getByText("检索词：gravity")).toBeTruthy();
});
