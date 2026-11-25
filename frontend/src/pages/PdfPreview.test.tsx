import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { PdfPreview } from "./PdfPreview";

const pdf = vi.hoisted(() => ({
  getDocument: vi.fn(),
  getPage: vi.fn(),
  render: vi.fn(),
  destroy: vi.fn(),
  cancel: vi.fn(),
}));
vi.mock("pdfjs-dist", () => ({
  GlobalWorkerOptions: {},
  getDocument: pdf.getDocument,
}));

beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
    setTransform: vi.fn(),
  } as unknown as CanvasRenderingContext2D);
  pdf.destroy.mockResolvedValue(undefined);
  pdf.render.mockImplementation(() => ({
    promise: Promise.resolve(),
    cancel: pdf.cancel,
  }));
  pdf.getPage.mockImplementation(async () => ({
    getViewport: () => ({ width: 600, height: 800 }),
    render: pdf.render,
  }));
  pdf.getDocument.mockImplementation(() => ({
    promise: Promise.resolve({ numPages: 2, getPage: pdf.getPage }),
    destroy: pdf.destroy,
  }));
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.clearAllMocks();
});

test("Scenario: Read and turn pages of a real PDF (component contract)", async () => {
  const user = userEvent.setup();
  const view = render(<PdfPreview filename="two-pages.pdf" url="blob:test" />);
  await waitFor(() =>
    expect(
      (screen.getByLabelText("two-pages.pdf 第 1 页") as HTMLCanvasElement)
        .hidden,
    ).toBe(false),
  );
  expect(
    (screen.getByRole("button", { name: "上一页" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  await user.click(screen.getByRole("button", { name: "下一页" }));
  await waitFor(() =>
    expect(
      (screen.getByLabelText("two-pages.pdf 第 2 页") as HTMLCanvasElement)
        .hidden,
    ).toBe(false),
  );
  expect(pdf.getPage).toHaveBeenLastCalledWith(2);
  expect(screen.getByText("第 2 / 2 页")).toBeTruthy();
  expect(
    (screen.getByRole("button", { name: "下一页" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  expect(
    (screen.getByRole("button", { name: "上一页" }) as HTMLButtonElement)
      .disabled,
  ).toBe(false);
  const canvas = screen.getByLabelText(
    "two-pages.pdf 第 2 页",
  ) as HTMLCanvasElement;
  expect(canvas.width / canvas.height).toBe(0.75);
  expect(canvas.style.height).toBe("auto");
  view.unmount();
  expect(pdf.destroy).toHaveBeenCalledOnce();
  expect(pdf.cancel).toHaveBeenCalled();
});

test("Scenario: Failed PDF preview offers recovery (drawing failure)", async () => {
  const user = userEvent.setup();
  pdf.render.mockImplementationOnce(() => ({
    promise: Promise.reject(new Error("drawing failed")),
    cancel: pdf.cancel,
  }));
  render(<PdfPreview filename="retry.pdf" url="blob:retry" />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("正在载入预览。")).toBeNull();
  expect(
    (screen.getByLabelText("retry.pdf 第 1 页") as HTMLCanvasElement).hidden,
  ).toBe(true);
  await user.click(screen.getByRole("button", { name: "重试预览" }));
  await waitFor(() =>
    expect(
      (screen.getByLabelText("retry.pdf 第 1 页") as HTMLCanvasElement).hidden,
    ).toBe(false),
  );
  expect(screen.queryByRole("alert")).toBeNull();
  expect(pdf.destroy).toHaveBeenCalled();
});

test("Scenario: Failed PDF preview offers recovery (document load and replacement)", async () => {
  const user = userEvent.setup();
  pdf.getDocument.mockImplementationOnce(() => ({
    promise: Promise.reject(new Error("invalid PDF")),
    destroy: pdf.destroy,
  }));
  const view = render(<PdfPreview filename="bad.pdf" url="blob:bad" />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: "重试预览" }));
  await waitFor(() =>
    expect(
      (screen.getByLabelText("bad.pdf 第 1 页") as HTMLCanvasElement).hidden,
    ).toBe(false),
  );
  view.rerender(<PdfPreview filename="new.pdf" url="blob:new" />);
  await waitFor(() =>
    expect(
      (screen.getByLabelText("new.pdf 第 1 页") as HTMLCanvasElement).hidden,
    ).toBe(false),
  );
  expect(pdf.getDocument).toHaveBeenLastCalledWith({ url: "blob:new" });
  expect(screen.queryByLabelText("bad.pdf 第 1 页")).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});
