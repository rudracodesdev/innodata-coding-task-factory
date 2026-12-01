import { expect, test } from "vitest";
import * as z from "../index";

test("uniqueBy accepts arrays with distinct selector keys", () => {
  const schema = z.array(z.object({ id: z.number(), name: z.string() })).uniqueBy((u) => u.id);
  const data = [
    { id: 1, name: "Alice" },
    { id: 2, name: "Bob" },
  ];
  expect(schema.parse(data)).toEqual(data);
});

test("uniqueBy reports all duplicate indices with custom issue paths", () => {
  const schema = z
    .array(z.object({ email: z.string() }))
    .uniqueBy((u) => u.email.toLowerCase(), "Duplicate email");
  const res = schema.safeParse([
    { email: "a@test.com" },
    { email: "b@test.com" },
    { email: "A@TEST.COM" },
    { email: "b@test.com" },
  ]);
  expect(res.success).toBe(false);
  if (!res.success) {
    expect(res.error.issues.map((i) => i.path)).toEqual([[2], [3]]);
    expect(res.error.issues[0].message).toBe("Duplicate email");
  }
});

test("uniqueBy operates on transformed element outputs", () => {
  const schema = z.array(z.string().trim()).uniqueBy((s) => s);
  expect(schema.safeParse(["foo", "  foo  "]).success).toBe(false);
});

test("uniqueBy accepts empty and single-element arrays", () => {
  const schema = z.array(z.number()).uniqueBy((n) => n);
  expect(schema.parse([])).toEqual([]);
  expect(schema.parse([42])).toEqual([42]);
});
