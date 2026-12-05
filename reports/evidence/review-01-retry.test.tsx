// Copy to frontend/src in the d5dc072 review checkout before running Vitest.
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import { LoginPage } from "./pages/LoginPage";

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

test("retry after the login connection recovers", async () => {
  const user = userEvent.setup();
  const request = vi.fn()
    .mockRejectedValueOnce(new TypeError("network"))
    .mockResolvedValueOnce(Response.json({ data: { token: "fixture-session" } }));
  vi.stubGlobal("fetch", request);
  render(
    <MemoryRouter initialEntries={["/login"]}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/library" element={<h1>已进入测试文献库</h1>} />
      </Routes>
    </MemoryRouter>,
  );
  const form = screen.getByRole("form", { name: "登录" });
  await user.type(within(form).getByLabelText("用户名"), "reader-one");
  await user.type(within(form).getByLabelText("密码"), "example-only");
  const submit = within(form).getByRole("button", { name: "登录" });
  await user.click(submit);
  expect(await screen.findByText("登录没有成功。网络可能中断。留在此页再试。")).toBeTruthy();
  expect(screen.queryByText("正在登录。")).toBeNull();
  expect(localStorage.getItem("paperclaw.token")).toBeNull();
  await user.click(submit);
  expect(await screen.findByRole("heading", { name: "已进入测试文献库" })).toBeTruthy();
  expect(request).toHaveBeenCalledTimes(2);
  expect(request.mock.calls[1]).toEqual(request.mock.calls[0]);
  expect(localStorage.getItem("paperclaw.token")).toBe("fixture-session");
});
