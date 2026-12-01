import { expect, test } from "vitest";
import * as z from "../index";

test("minEntropy accepts strings meeting Shannon entropy threshold", () => {
  const schema = z.string().minEntropy(2.5);
  expect(schema.parse("aB3$xY9!qW2@")).toBe("aB3$xY9!qW2@");
  expect(schema.safeParse("abcdefgh").success).toBe(true);
});

test("minEntropy rejects low-entropy repeated strings with custom issue", () => {
  const schema = z.string().minEntropy(1.5, "Password entropy too low");
  const res = schema.safeParse("aaaaaaaaaa");
  expect(res.success).toBe(false);
  if (!res.success) {
    expect(res.error.issues[0].code).toBe("custom");
    expect(res.error.issues[0].message).toBe("Password entropy too low");
  }
});

test("minEntropy counts multi-byte Unicode code points accurately", () => {
  const schema = z.string().minEntropy(2.0);
  expect(schema.safeParse("😀🚀🔥🎉").success).toBe(true);
  const strictSchema = z.string().minEntropy(2.01);
  expect(strictSchema.safeParse("😀🚀🔥🎉").success).toBe(false);
});

test("minEntropy handles empty strings and zero thresholds", () => {
  expect(z.string().minEntropy(0).safeParse("").success).toBe(true);
  expect(z.string().minEntropy(0.1).safeParse("").success).toBe(false);
});
