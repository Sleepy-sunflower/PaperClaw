import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { ReaderManagementPage } from "./ReaderManagementPage";

beforeEach(() => localStorage.setItem("paperclaw.token", "test-token"));
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

const papers = [
  { id: "p1", filename: "First.pdf" },
  { id: "p2", filename: "Second.pdf" },
];
const initial = { id: "s1", name: "阅读引导", instructions: "原有指引" };
const data = (value: unknown, status = 200) =>
  Response.json({ data: value }, { status });

test("Scenario: The chosen agent expands above the skill list", async () => {
  const user = userEvent.setup();
  const base = {
    is_default: false,
    scope_mode: "library",
    skill_ids: ["s1"],
    paper_ids: [],
  };
  start((url) =>
    data(
      url.endsWith("/agents")
        ? [
            { ...base, id: "a1", name: "第一位", role_prompt: "先读摘要" },
            { ...base, id: "a2", name: "第二位", role_prompt: "先读限制" },
          ]
        : url.endsWith("/skills")
          ? [initial]
          : papers,
    ),
  );
  const second = await screen.findByRole("button", {
    name: "编辑 Agent 第二位",
  });
  second.focus();
  await user.keyboard("{Enter}");
  let editor = screen.getByRole("form", { name: "编辑 Agent" });
  const skills = screen.getByRole("region", { name: "Skill 列表" });
  expect(second.closest("li")?.contains(editor)).toBe(true);
  expect(
    editor.compareDocumentPosition(skills) & Node.DOCUMENT_POSITION_FOLLOWING,
  ).toBeTruthy();
  expect(document.activeElement).toBe(
    within(editor).getByRole("textbox", { name: "名称" }),
  );
  expect(
    (
      within(editor).getByRole("textbox", {
        name: "角色提示词",
      }) as HTMLTextAreaElement
    ).value,
  ).toBe("先读限制");
  const first = screen.getByRole("button", { name: "编辑 Agent 第一位" });
  await user.click(first);
  editor = screen.getByRole("form", { name: "编辑 Agent" });
  expect(first.closest("li")?.contains(editor)).toBe(true);
  expect(
    (
      within(editor).getByRole("textbox", {
        name: "角色提示词",
      }) as HTMLTextAreaElement
    ).value,
  ).toBe("先读摘要");
});

function start(handle: (url: string, options: RequestInit) => Response) {
  const requests = vi.fn(async (url: string, options: RequestInit) =>
    handle(url, options),
  );
  vi.stubGlobal("fetch", requests);
  render(
    <MemoryRouter>
      <ReaderManagementPage />
    </MemoryRouter>,
  );
  return requests;
}

test("Scenario: User creates and edits a personal reading configuration; Scenario: Configuration inputs are validated and rendered as text", async () => {
  const user = userEvent.setup();
  let rejected = false;
  const requests = start((url, options) => {
    if (options.method === "GET")
      return data(
        url.endsWith("papers")
          ? papers
          : url.endsWith("skills")
            ? [initial]
            : [],
      );
    const sent = JSON.parse(options.body as string);
    if (url.endsWith("/skills")) return data({ id: "s2", ...sent }, 201);
    if (url.endsWith("/agents")) {
      if (!rejected) {
        rejected = true;
        return Response.json({ message: "请检查绑定。" }, { status: 400 });
      }
      return data({ id: "a1", ...sent }, 201);
    }
    return data({ id: url.endsWith("/a1") ? "a1" : "s2", ...sent });
  });
  await user.click(await screen.findByRole("button", { name: "新建 Skill" }));
  let form = screen.getByRole("form", { name: "新建 Skill" });
  fireEvent.change(within(form).getByRole("textbox", { name: "名称" }), {
    target: { value: "方法" },
  });
  const prompt = "先读方法\n<b>原样显示</b>";
  fireEvent.change(within(form).getByRole("textbox", { name: "技能提示词" }), {
    target: { value: prompt },
  });
  await user.click(within(form).getByRole("button", { name: "保存 Skill" }));
  await user.click(
    await screen.findByRole("button", { name: "编辑 Skill 方法" }),
  );
  form = screen.getByRole("form", { name: "编辑 Skill" });
  expect(
    (
      within(form).getByRole("textbox", {
        name: "技能提示词",
      }) as HTMLTextAreaElement
    ).value,
  ).toBe(prompt);
  expect(form.querySelector("b")).toBeNull();
  fireEvent.change(within(form).getByRole("textbox", { name: "技能提示词" }), {
    target: { value: prompt + "\n补充" },
  });
  await user.click(within(form).getByRole("button", { name: "保存 Skill" }));
  expect(requests).toHaveBeenLastCalledWith(
    "/api/v1/skills/s2",
    expect.objectContaining({ method: "PATCH" }),
  );
  await user.click(screen.getByRole("button", { name: "新建 Agent" }));
  form = screen.getByRole("form", { name: "新建 Agent" });
  fireEvent.change(within(form).getByRole("textbox", { name: "名称" }), {
    target: { value: "专题" },
  });
  fireEvent.change(within(form).getByRole("textbox", { name: "角色提示词" }), {
    target: { value: "审阅研究方法" },
  });
  const addTemplate = within(form).getByRole("button", {
    name: "添加问题模板",
  });
  for (let index = 1; index <= 5; index++) await user.click(addTemplate);
  expect((addTemplate as HTMLButtonElement).disabled).toBe(true);
  const templateField = (index: number) =>
    within(form).getByRole("textbox", {
      name: `问题模板 ${index}`,
    }) as HTMLTextAreaElement;
  fireEvent.change(templateField(1), { target: { value: "  <b>方法</b>  " } });
  fireEvent.change(templateField(4), { target: { value: "实验" } });
  await user.click(
    within(form).getByRole("button", { name: "移除问题模板 2" }),
  );
  expect(templateField(3).value).toBe("实验");
  await user.click(within(form).getByRole("checkbox", { name: "阅读引导" }));
  await user.click(within(form).getByRole("checkbox", { name: "方法" }));
  await user.click(within(form).getByRole("button", { name: "上移 方法" }));
  await user.click(within(form).getByRole("radio", { name: "指定文献" }));
  await user.click(within(form).getByRole("checkbox", { name: "First.pdf" }));
  await user.click(within(form).getByRole("checkbox", { name: "Second.pdf" }));
  await user.click(within(form).getByRole("button", { name: "保存 Agent" }));
  expect(await within(form).findByRole("alert")).toBeTruthy();
  expect(templateField(1).value).toBe("  <b>方法</b>  ");
  expect(
    (within(form).getByRole("textbox", { name: "名称" }) as HTMLInputElement)
      .value,
  ).toBe("专题");
  await user.click(within(form).getByRole("button", { name: "保存 Agent" }));
  await screen.findByRole("button", { name: "编辑 Agent 专题" });
  expect(requests).toHaveBeenLastCalledWith(
    "/api/v1/agents",
    expect.objectContaining({
      method: "POST",
      headers: expect.objectContaining({ Authorization: "Bearer test-token" }),
      body: JSON.stringify({
        name: "专题",
        role_prompt: "审阅研究方法",
        question_templates: ["<b>方法</b>", "实验"],
        skill_ids: ["s2", "s1"],
        scope_mode: "selected",
        paper_ids: ["p1", "p2"],
      }),
    }),
  );
  await user.click(screen.getByRole("button", { name: "编辑 Agent 专题" }));
  form = screen.getByRole("form", { name: "编辑 Agent" });
  expect(templateField(1).value).toBe("<b>方法</b>");
  expect(templateField(2).value).toBe("实验");
  expect(form.querySelector("b")).toBeNull();
  await user.click(within(form).getByRole("radio", { name: "整个文献库" }));
  await user.click(within(form).getByRole("button", { name: "保存 Agent" }));
  expect(requests).toHaveBeenLastCalledWith(
    "/api/v1/agents/a1",
    expect.objectContaining({
      method: "PATCH",
      body: expect.stringContaining('"scope_mode":"library","paper_ids":[]'),
    }),
  );
});

test("Scenario: Deletion respects skill and paper dependencies", async () => {
  const user = userEvent.setup();
  let fail = true;
  const requests = start((url, options) => {
    if (options.method === "DELETE") {
      return fail
        ? Response.json({ message: "此技能仍被 Agent 使用。" }, { status: 409 })
        : data({ deleted: true });
    }
    return data(url.endsWith("skills") ? [initial] : []);
  });
  const remove = await screen.findByRole("button", {
    name: "删除 Skill 阅读引导",
  });
  await user.click(remove);
  let dialog = screen.getByRole("alertdialog");
  await user.click(within(dialog).getByRole("button", { name: "取消" }));
  expect(
    requests.mock.calls.filter(([, options]) => options.method === "DELETE"),
  ).toHaveLength(0);
  await user.click(remove);
  dialog = screen.getByRole("alertdialog");
  await user.click(within(dialog).getByRole("button", { name: "确认删除" }));
  expect((await within(dialog).findByRole("alert")).textContent).toContain(
    "仍被 Agent 使用",
  );
  fail = false;
  await user.click(within(dialog).getByRole("button", { name: "确认删除" }));
  expect(await screen.findByText("Skill 已删除。")).toBeTruthy();
  expect(
    screen.queryByRole("button", { name: "删除 Skill 阅读引导" }),
  ).toBeNull();
});

test("Management lists can recover after a load failure", async () => {
  const user = userEvent.setup();
  let failure = true;
  start((url) =>
    url.endsWith("skills") && failure
      ? Response.json({}, { status: 503 })
      : data([]),
  );
  await screen.findByRole("alert");
  failure = false;
  await user.click(screen.getByRole("button", { name: "重试" }));
  expect(
    await screen.findByRole("button", { name: "新建 Skill" }),
  ).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
});
