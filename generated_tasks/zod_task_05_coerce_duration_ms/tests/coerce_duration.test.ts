import { expect, test } from "vitest";
import * as z from "../index";

test("coerce.durationMs parses single and compound unit strings", () => {
  const schema = z.coerce.durationMs();
  expect(schema.parse("500ms")).toBe(500);
  expect(schema.parse("2.5s")).toBe(2500);
  expect(schema.parse("1h 30m")).toBe(5_400_000);
  expect(schema.parse("1d 2h 10s")).toBe(93_610_000);
});

test("coerce.durationMs passes through finite non-negative numbers", () => {
  const schema = z.coerce.durationMs();
  expect(schema.parse(0)).toBe(0);
  expect(schema.parse(1250)).toBe(1250);
});

test("coerce.durationMs rejects malformed strings negative values and invalid types", () => {
  const schema = z.coerce.durationMs();
  expect(schema.safeParse("").success).toBe(false);
  expect(schema.safeParse("   ").success).toBe(false);
  expect(schema.safeParse("-5s").success).toBe(false);
  expect(schema.safeParse("10w").success).toBe(false);
  expect(schema.safeParse("abc").success).toBe(false);
  expect(schema.safeParse(null).success).toBe(false);
  expect(schema.safeParse(undefined).success).toBe(false);
});

test("coerce.durationMs composes with downstream ZodNumber checks", () => {
  const schema = z.coerce.durationMs().min(1000).max(60_000);
  expect(schema.safeParse("500ms").success).toBe(false);
  expect(schema.parse("5s")).toBe(5000);
  expect(schema.safeParse("2m").success).toBe(false);
});
