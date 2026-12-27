import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";

import { checked } from "../lib/meko";

describe("a case file from Meko", () => {
  const text = '{"number": 1}';
  const proof = createHash("sha256").update(text).digest("hex");

  it("is passed on when its hash is the one in the shared entry", () => {
    expect(checked(Buffer.from(text).toString("base64"), proof)).toBe(text);
  });

  it("is refused when one byte differs", () => {
    expect(() => checked(Buffer.from(`${text} `).toString("base64"), proof)).toThrow("does not match");
  });
});
