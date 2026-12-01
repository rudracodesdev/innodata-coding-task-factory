import { expect, test } from "vitest";
import * as z from "../index";

test("clamp constrains values below min and above max", () => {
  const schema = z.number().clamp(0, 100);
  expect(schema.parse(-25)).toBe(0);
  expect(schema.parse(150)).toBe(100);
});

test("clamp preserves values within inclusive bounds and normalizes negative zero", () => {
  const schema = z.number().clamp(0, 10);
  expect(schema.parse(0)).toBe(0);
  expect(schema.parse(7.5)).toBe(7.5);
  expect(schema.parse(10)).toBe(10);
  expect(Object.is(schema.parse(-0), 0)).toBe(true);
});

test("clamp throws synchronously when min exceeds max", () => {
  expect(() => z.number().clamp(10, 5)).toThrow("Invalid clamp bounds: min cannot exceed max");
  expect(() => z.number().clamp(Number.NaN, 5)).toThrow();
});

test("clamp still rejects NaN and non-numeric inputs", () => {
  const schema = z.number().clamp(0, 10);
  expect(schema.safeParse(Number.NaN).success).toBe(false);
  expect(schema.safeParse("5").success).toBe(false);
});
