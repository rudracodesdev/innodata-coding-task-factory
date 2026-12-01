# Feature Request: Add human-readable duration coercion (`z.coerce.durationMs()`)

## Overview
Add `z.coerce.durationMs(params?)` to parse human-readable duration strings (`ms`, `s`, `m`, `h`, `d`, including compound forms like `'1h 30m'`) and finite numbers into a `ZodNumber` representing milliseconds.

## Target API
Implement the following public interface on `coerce` in `src/types.ts` (re-exported via `src/index.ts` as applicable):

```ts
durationMs(params?: RawCreateParams): ZodNumber
```

## Functional Requirements
- Accept finite non-negative numbers directly as millisecond values.
- Parse case-insensitive duration strings consisting of one or more `<number><unit>` tokens separated by optional whitespace, where units are `ms` (1), `s` (1000), `m` (60000), `h` (3600000), and `d` (86400000).
- Reject empty strings, whitespace-only strings, negative durations, unknown units, and non-string/non-number inputs.
- Return a standard `ZodNumber` instance so downstream `.min()`, `.max()`, and `.int()` checks compose natively.

## Edge Cases & Compatibility
- Supports decimal values like `'1.5s'` -> `1500` and `'2.5m'` -> `150000`.
- Supports compound expressions like `'2h 15m 30s'` -> `8130000`.
- Rejects malformed inputs like `'10w'`, `'abc'`, `''`, `null`, `undefined`, or `NaN`.

## Error Semantics
Emits `ZodIssueCode.invalid_type` (expected `'number'`) when coercion fails.

## Verification
All existing Zod test suites must continue to pass without regression, and all new unit tests covering the requirements above must pass under `pnpm vitest run`.
