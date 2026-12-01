import { expect, test } from "vitest";
import * as z from "../index";

test("mask redacts specified keys in parsed output without mutating input", () => {
  const schema = z
    .object({
      username: z.string(),
      apiKey: z.string().min(8),
      role: z.string(),
    })
    .mask({ apiKey: true });

  const raw = { username: "rudra", apiKey: "sk-secret-12345", role: "admin" };
  const parsed = schema.parse(raw);

  expect(parsed).toEqual({
    username: "rudra",
    apiKey: "***",
    role: "admin",
  });
  expect(raw.apiKey).toBe("sk-secret-12345");
});

test("mask supports custom replacement strings", () => {
  const schema = z
    .object({ token: z.string(), id: z.number() })
    .mask({ token: true }, "[REDACTED]");
  expect(schema.parse({ token: "abc", id: 1 })).toEqual({
    token: "[REDACTED]",
    id: 1,
  });
});

test("mask validates masked fields before redaction", () => {
  const schema = z
    .object({ secret: z.string().min(10) })
    .mask({ secret: true });
  expect(schema.safeParse({ secret: "short" }).success).toBe(false);
});

test("mask leaves omitted optional fields undefined", () => {
  const schema = z
    .object({ name: z.string(), ssn: z.string().optional() })
    .mask({ ssn: true });
  const parsed = schema.parse({ name: "Ada" });
  expect(parsed).toEqual({ name: "Ada" });
  expect("ssn" in parsed).toBe(false);
});
