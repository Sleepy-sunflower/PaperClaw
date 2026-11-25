import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

function start(path = "/library", files: object[] = []): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(
      async (url: string) =>
        new Response(
          JSON.stringify({
            code: "ok",
            data: String(url).endsWith("/sessions/current")
              ? { username: "reader-one" }
              : files,
          }),
        ),
    ),
  );
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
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
  ).toBe("page");
  expect(
    within(navigation)
      .getByRole("link", { name: "文献库" })
      .getAttribute("aria-current"),
  ).toBeNull();
  expect(screen.getByRole("heading", { name: "文献引路" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "登出" })).toBeTruthy();
  expect(within(sidebar).getByText("reader-one")).toBeTruthy();
});

test.each(["/library", "/reader"])(
  "Scenario: Unauthenticated visitor sees only authentication (%s)",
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
  const empty = screen.getByRole("region", { name: "阅读助手状态" });
  expect(within(empty).getByText(/提问功能尚未开放/)).toBeTruthy();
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
