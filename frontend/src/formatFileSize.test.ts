import { expect, test } from "vitest";
import { formatFileSize } from "./formatFileSize";

test.each([
  [0, "0 B"],
  [1023, "1,023 B"],
  [1024, "1 KB"],
  [1234, "1.2 KB"],
  [632795, "618 KB"],
  [1048576, "1 MB"],
  [1073741824, "1 GB"],
])("formats %i bytes as %s", (bytes, expected) => {
  expect(formatFileSize(bytes)).toBe(expected);
});
