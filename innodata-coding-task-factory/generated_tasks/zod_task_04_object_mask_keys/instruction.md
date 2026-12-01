# Feature Request: Add non-destructive field redaction (`z.object(...).mask()`)

## Overview
Extend `ZodObject` with `.mask(maskMap, replacement?)` so specified keys are validated normally against their field schemas and then redacted to `replacement` (default `'***'`) in the parsed output.

## Target API
Implement the following public interface on `ZodObject` in `src/types.ts` (re-exported via `src/index.ts` as applicable):

```ts
mask<M extends { [k in keyof T]?: true }>(maskMap: M, replacement?: string): ZodObject<...>
```

## Functional Requirements
- Validate all fields against their underlying schemas BEFORE applying masking.
- For every key present in the validated output where `maskMap[key] === true`, replace its output value with `replacement` (default `'***'`).
- Do not mutate the raw input object passed to `.parse(input)`.
- Optional keys omitted from input (`undefined`) remain omitted rather than injected as masked strings.

## Edge Cases & Compatibility
- Invalid field values (e.g., wrong type on a masked field) still fail validation before masking occurs.
- Supports custom replacement strings such as `'[REDACTED]'` or `''`.
- Works alongside `.strict()`, `.passthrough()`, and `.partial()`.

## Error Semantics
Preserves all underlying field validation errors; never masks invalid field values.

## Verification
All existing Zod test suites must continue to pass without regression, and all new unit tests covering the requirements above must pass under `pnpm vitest run`.
