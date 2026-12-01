# Feature Request: Add Shannon entropy validation check (`z.string().minEntropy()`)

## Overview
Extend `ZodString` with a `.minEntropy(bits, message?)` validation method that computes the Shannon entropy in bits per character across Unicode code points and rejects strings whose entropy falls strictly below `bits`.

## Target API
Implement the following public interface on `ZodString` in `src/types.ts` (re-exported via `src/index.ts` as applicable):

```ts
minEntropy(bits: number, message?: errorUtil.ErrMessage): ZodString
```

## Functional Requirements
- Compute Shannon entropy H = -sum(p_i * log2(p_i)) over Unicode code points (`Array.from(input)`).
- Empty strings have an entropy of 0 bits.
- Validation succeeds when computed entropy >= `bits`; otherwise emits a `ZodIssueCode.custom` issue.
- Chains immutably with all existing `ZodString` checks (`.min()`, `.max()`, `.email()`, `.trim()`, etc.).

## Edge Cases & Compatibility
- Multi-byte Unicode characters (emoji, accented glyphs) must be counted as single code points via `Array.from`.
- Single-character repeated strings (e.g., `'aaaaaaaa'`) have entropy 0 and fail when `bits > 0`.
- Threshold `bits <= 0` accepts any valid string including empty strings.

## Error Semantics
Emits `ZodIssueCode.custom` with default message `String entropy must be at least ${bits} bits` unless overridden.

## Verification
All existing Zod test suites must continue to pass without regression, and all new unit tests covering the requirements above must pass under `pnpm vitest run`.
