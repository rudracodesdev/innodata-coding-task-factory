# Feature Request: Add deterministic range clamping modifier (`z.number().clamp()`)

## Overview
Extend `ZodNumber` with `.clamp(min, max)` so valid numeric inputs outside `[min, max]` are deterministically clamped to `min` or `max` during parsing while preserving type and NaN checks.

## Target API
Implement the following public interface on `ZodNumber` in `src/types.ts` (re-exported via `src/index.ts` as applicable):

```ts
clamp(min: number, max: number): ZodNumber
```

## Functional Requirements
- Throw a synchronous `Error('Invalid clamp bounds: min cannot exceed max')` if `min > max` or either bound is `NaN`.
- During `.parse()` / `.safeParse()`, values `< min` resolve to `min` and values `> max` resolve to `max`.
- Values already within `[min, max]` pass through unchanged.
- Clamping applies in sequence with `.int()`, `.finite()`, `.multipleOf()`, and subsequent checks.

## Edge Cases & Compatibility
- Negative zero `-0` clamped with `min = 0` normalizes cleanly to `0`.
- Non-number inputs and `NaN` still fail with standard `invalid_type` issues.
- Chaining `.min(5).clamp(0, 10)` runs checks in declaration order.

## Error Semantics
Throws `Error` at schema definition time when `min > max`; emits standard `ZodNumber` issues on non-numeric or NaN input.

## Verification
All existing Zod test suites must continue to pass without regression, and all new unit tests covering the requirements above must pass under `pnpm vitest run`.
