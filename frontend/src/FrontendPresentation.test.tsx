import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation, useNavigate } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

function renderAt(path: string) {
  const history = { pathname: path, go: (_delta: number) => {} };
  function NavigationProbe() {
    history.pathname = useLocation().pathname;
    history.go = useNavigate();
    return null;
  }
  render(
    <MemoryRouter initialEntries={[path]}>
      <NavigationProbe />
      <App />
    </MemoryRouter>,
  );
  return history;
}

function start(path = "/library", files: object[] = []) {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify({
            code: "ok",
            data: String(url).endsWith("/sessions/current")
              ? { username: "reader-one" }
              : String(url).endsWith("/agents")
                ? [
                    {
                      id: "agent-default",
                      name: "阅读助手",
                      role_prompt: "阅读角色",
                      is_default: true,
                      scope_mode: "library",
                      skill_ids: ["skill-default"],
                      paper_ids: [],
                    },
                  ]
                : files,
          }),
        ),
    ),
  );
  return renderAt(path);
}

beforeEach(() => {
  localStorage.setItem("paperclaw.token", "test-token");
});
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

test("Scenario: Navigate between authenticated pages", async () => {
  const user = userEvent.setup();
  start();
  const sidebar = screen.getByRole("complementary");
  expect(await within(sidebar).findByText("reader-one")).toBeTruthy();
  expect(screen.queryByText("每一份文献，属于你自己。")).toBeNull();
  expect(screen.getByRole("main").querySelector(".user-label")).toBeNull();
  const navigation = screen.getByRole("navigation", { name: "主导航" });
  expect(
    within(navigation)
      .getAllByRole("link")
      .map((item) => item.getAttribute("href")),
  ).toEqual(["/library", "/reader"]);
  expect(
    within(navigation)
      .getByRole("link", { name: "文献库" })
      .getAttribute("aria-current"),
  ).toBe("page");
  expect(screen.getByRole("main")).toBeTruthy();
  expect(screen.getByRole("button", { name: "登出" })).toBeTruthy();
  await user.click(within(navigation).getByRole("link", { name: "阅读助手" }));
  expect(
    within(navigation)
      .getByRole("link", { name: "阅读助手" })
      .getAttribute("aria-current"),
  ).toBe("location");
  expect(
    within(navigation)
      .getByRole("link", { name: "文献库" })
      .getAttribute("aria-current"),
  ).toBeNull();
  expect(screen.getByRole("heading", { name: "文献引路" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "登出" })).toBeTruthy();
  expect(within(sidebar).getByText("reader-one")).toBeTruthy();
  const tabs = screen.getByRole("navigation", { name: "阅读助手页签" });
  expect(
    within(tabs)
      .getByRole("link", { name: "提问" })
      .getAttribute("aria-current"),
  ).toBe("page");
  await user.click(within(tabs).getByRole("link", { name: "助手管理" }));
  expect(screen.getByRole("heading", { name: "助手管理" })).toBeTruthy();
  expect(
    within(tabs)
      .getByRole("link", { name: "助手管理" })
      .getAttribute("aria-current"),
  ).toBe("page");
  expect(
    within(navigation)
      .getByRole("link", { name: "阅读助手" })
      .getAttribute("aria-current"),
  ).toBe("location");
});

test("Scenario: Reader tabs follow their existing URLs", async () => {
  const user = userEvent.setup();
  const router = start("/reader/manage");
  function current(name: string) {
    return within(screen.getByRole("navigation", { name: "阅读助手页签" }))
      .getByRole("link", { name })
      .getAttribute("aria-current");
  }
  expect(current("助手管理")).toBe("page");
  screen.getByRole("link", { name: "提问" }).focus();
  await user.keyboard("{Enter}");
  expect(router.pathname).toBe("/reader");
  expect(current("提问")).toBe("page");
  await act(async () => {
    router.go(-1);
  });
  expect(router.pathname).toBe("/reader/manage");
  expect(current("助手管理")).toBe("page");
  await act(async () => {
    router.go(1);
  });
  expect(current("提问")).toBe("page");
});

test("Scenario: Returning from management preserves the draft and refreshes the agent; Scenario: Reader can retry the agent list", async () => {
  const user = userEvent.setup();
  const seeded = {
    id: "default",
    name: "全库助手",
    role_prompt: "Read locally",
    is_default: true,
    scope_mode: "library",
    skill_ids: ["skill"],
    paper_ids: [] as string[],
  };
  let agent = { ...seeded, id: "methods", name: "方法助手", is_default: false };
  let removed = false;
  let failRefresh = false;
  let query = "";
  const requests = vi.fn(async (url: string, options?: RequestInit) => {
    if (url.endsWith("/questions")) {
      query = options?.body as string;
      return new Response(
        'event: done\ndata: {"code":"ok","data":{"outcome":"no_match"}}\n\n',
        {
          headers: { "Content-Type": "text/event-stream" },
        },
      );
    }
    if (url.endsWith("/agents/methods")) {
      if (options?.method === "DELETE") {
        removed = true;
        return Response.json({ data: {} });
      }
      agent = { ...agent, ...JSON.parse(options?.body as string) };
      return Response.json({ data: agent });
    }
    if (url.endsWith("/agents") && failRefresh)
      return Response.json({}, { status: 503 });
    const data = url.endsWith("/agents")
      ? removed
        ? [seeded]
        : [seeded, agent]
      : url.endsWith("/papers")
        ? [{ id: "paper", filename: "Method.pdf" }]
        : url.endsWith("/skills")
          ? [{ id: "skill", name: "提示", instructions: "Read" }]
          : { username: "reader-one" };
    return Response.json({ data });
  });
  vi.stubGlobal("fetch", requests);
  renderAt("/reader");
  const input = (await screen.findByRole("textbox", {
    name: "问题",
  })) as HTMLTextAreaElement;
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Agent" }),
    "methods",
  );
  fireEvent.change(input, { target: { value: "保留这个草稿" } });
  await user.click(screen.getByRole("link", { name: "助手管理" }));
  expect(screen.queryByRole("textbox", { name: "问题" })).toBeNull();
  await user.click(
    await screen.findByRole("button", { name: "编辑 Agent 方法助手" }),
  );
  const form = screen.getByRole("form", { name: "编辑 Agent" });
  fireEvent.change(within(form).getByRole("textbox", { name: "名称" }), {
    target: { value: "新版方法助手" },
  });
  await user.click(within(form).getByRole("radio", { name: "指定文献" }));
  await user.click(within(form).getByRole("checkbox", { name: "Method.pdf" }));
  await user.click(within(form).getByRole("button", { name: "保存 Agent" }));
  await screen.findByText("Agent 已保存。");

  failRefresh = true;
  await user.click(screen.getByRole("link", { name: "提问" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(input.value).toBe("保留这个草稿");
  expect(
    (screen.getByRole("button", { name: "发送" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  failRefresh = false;
  await user.click(screen.getByRole("button", { name: "重试" }));
  await screen.findByRole("option", { name: "新版方法助手" });
  expect(
    (screen.getByRole("combobox", { name: "Agent" }) as HTMLSelectElement)
      .value,
  ).toBe("methods");
  expect(screen.getByText("1 篇指定文献")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "发送" }));
  await screen.findByText("资料里没有相关内容");
  expect(JSON.parse(query)).toEqual({
    question: "保留这个草稿",
    agent_id: "methods",
  });

  fireEvent.change(input, { target: { value: "第二个草稿" } });
  await user.click(screen.getByRole("link", { name: "助手管理" }));
  await user.click(
    await screen.findByRole("button", { name: "删除 Agent 新版方法助手" }),
  );
  await user.click(
    within(screen.getByRole("alertdialog")).getByRole("button", {
      name: "确认删除",
    }),
  );
  await screen.findByText("Agent 已删除。");
  await user.click(screen.getByRole("link", { name: "提问" }));
  await screen.findByText(/当前选中「全库助手」/);
  expect(input.value).toBe("第二个草稿");
  expect(screen.getByText("保留这个草稿")).toBeTruthy();
});

test.each(["/library", "/reader", "/reader/manage"])(
  "Scenario: Unauthenticated visitor sees only authentication; Scenario: Open either entry (%s)",
  (path) => {
    localStorage.clear();
    start(path);
    expect(screen.getByRole("form", { name: "登录" })).toBeTruthy();
    expect(screen.getByRole("form", { name: "注册" })).toBeTruthy();
    expect(screen.queryByRole("navigation")).toBeNull();
    expect(screen.queryByRole("heading", { name: "文献引路" })).toBeNull();
    expect(screen.queryByRole("button", { name: "登出" })).toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  },
);

test("Scenario: Reader empty state does not imply implemented chat", async () => {
  const user = userEvent.setup();
  start("/reader");
  const empty = await screen.findByRole("region", { name: "阅读助手状态" });
  expect(
    within(empty).getByText(/请先上传文献，等待入库完成后再提问/),
  ).toBeTruthy();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  await user.click(within(empty).getByRole("link", { name: /返回文献库/ }));
  expect(await screen.findByText("reader-one")).toBeTruthy();
});

// These verify that controls remain in the accessible document on resize.
// Actual CSS overflow, scale and screenshots require the browser acceptance task.
test.each([
  ["Narrow viewport retains all library actions", 320],
  ["Desktop zoom retains navigation and controls", 1440],
])("Scenario: %s", async (_scenario, width) => {
  vi.stubGlobal("innerWidth", width);
  start("/library", [
    {
      id: "a",
      filename: "x".repeat(196) + ".pdf",
      size_bytes: 10,
      page_count: null,
      status: "待处理",
      created_at: "2026-11-11T00:00:00Z",
    },
  ]);
  expect(await screen.findByRole("button", { name: "预览" })).toBeTruthy();
  vi.stubGlobal("innerWidth", width === 1440 ? 720 : 390);
  window.dispatchEvent(new Event("resize"));
  for (const name of ["上传", "预览", "下载", "删除", "登出"]) {
    expect(screen.getByRole("button", { name })).toBeTruthy();
  }
  expect(screen.getByRole("navigation", { name: "主导航" })).toBeTruthy();
  expect(screen.getByLabelText("选择 PDF 文件")).toBeTruthy();
});
