# Feature Request: Add selector-based uniqueness validation (`z.array(...).uniqueBy()`)

## Overview
Extend `ZodArray` with `.uniqueBy(selector, message?)` to enforce that all parsed array items map to distinct keys under `selector`, reporting precise element index paths on duplicates.

## Target API
Implement the following public interface on `ZodArray` in `src/types.ts` (re-exported via `src/index.ts` as applicable):

```ts
uniqueBy<K>(selector: (item: T['_output']) => K, message?: errorUtil.ErrMessage): ZodArray<T, Cardinality>
```

## Functional Requirements
- Evaluate `selector(element)` sequentially across parsed array items after element schemas succeed.
- Track seen keys in a JavaScript `Set` using SameValueZero equality.
- When a duplicate key is encountered at index `i`, record a `ZodIssueCode.custom` issue at path `[i]`.
- Continue checking remaining elements so all duplicate indices are reported in a single `ZodError`.

## Edge Cases & Compatibility
- Empty arrays and single-element arrays always pass `.uniqueBy()`.
- Supports primitive keys (`string`, `number`, `boolean`) as well as object reference keys.
- Preserves element transformations (e.g., `z.string().trim()`) before invoking `selector`.

## Error Semantics
Emits `ZodIssueCode.custom` with `path: [duplicateIndex]` and default message `Duplicate array element detected`.

## Verification
All existing Zod test suites must continue to pass without regression, and all new unit tests covering the requirements above must pass under `pnpm vitest run`.
