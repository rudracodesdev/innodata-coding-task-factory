from __future__ import annotations

import json
import os
from typing import List

from .models import FeatureBlueprint, ModuleSymbol


ORTHOGONALITY_AXES = [
    "validation_constraint",
    "value_normalization",
    "collection_uniqueness",
    "output_redaction",
    "coercion_pipeline",
]


CURATED_ZOD_BLUEPRINTS: List[FeatureBlueprint] = [
    FeatureBlueprint(
        task_id="zod_task_01",
        slug="zod_task_01_string_entropy",
        title="Add Shannon entropy validation check (`z.string().minEntropy()`)",
        orthogonality_axis="validation_constraint",
        target_file="src/types.ts",
        target_symbol="ZodString",
        summary=(
            "Extend `ZodString` with a `.minEntropy(bits, message?)` validation method that computes "
            "the Shannon entropy in bits per character across Unicode code points and rejects strings "
            "whose entropy falls strictly below `bits`."
        ),
        api_signature="minEntropy(bits: number, message?: errorUtil.ErrMessage): ZodString",
        behavioral_rules=[
            "Compute Shannon entropy H = -sum(p_i * log2(p_i)) over Unicode code points (`Array.from(input)`).",
            "Empty strings have an entropy of 0 bits.",
            "Validation succeeds when computed entropy >= `bits`; otherwise emits a `ZodIssueCode.custom` issue.",
            "Chains immutably with all existing `ZodString` checks (`.min()`, `.max()`, `.email()`, `.trim()`, etc.).",
        ],
        edge_cases=[
            "Multi-byte Unicode characters (emoji, accented glyphs) must be counted as single code points via `Array.from`.",
            "Single-character repeated strings (e.g., `'aaaaaaaa'`) have entropy 0 and fail when `bits > 0`.",
            "Threshold `bits <= 0` accepts any valid string including empty strings.",
        ],
        error_semantics="Emits `ZodIssueCode.custom` with default message `String entropy must be at least ${bits} bits` unless overridden.",
    ),
    FeatureBlueprint(
        task_id="zod_task_02",
        slug="zod_task_02_number_clamp_range",
        title="Add deterministic range clamping modifier (`z.number().clamp()`)",
        orthogonality_axis="value_normalization",
        target_file="src/types.ts",
        target_symbol="ZodNumber",
        summary=(
            "Extend `ZodNumber` with `.clamp(min, max)` so valid numeric inputs outside `[min, max]` "
            "are deterministically clamped to `min` or `max` during parsing while preserving type and NaN checks."
        ),
        api_signature="clamp(min: number, max: number): ZodNumber",
        behavioral_rules=[
            "Throw a synchronous `Error('Invalid clamp bounds: min cannot exceed max')` if `min > max` or either bound is `NaN`.",
            "During `.parse()` / `.safeParse()`, values `< min` resolve to `min` and values `> max` resolve to `max`.",
            "Values already within `[min, max]` pass through unchanged.",
            "Clamping applies in sequence with `.int()`, `.finite()`, `.multipleOf()`, and subsequent checks.",
        ],
        edge_cases=[
            "Negative zero `-0` clamped with `min = 0` normalizes cleanly to `0`.",
            "Non-number inputs and `NaN` still fail with standard `invalid_type` issues.",
            "Chaining `.min(5).clamp(0, 10)` runs checks in declaration order.",
        ],
        error_semantics="Throws `Error` at schema definition time when `min > max`; emits standard `ZodNumber` issues on non-numeric or NaN input.",
    ),
    FeatureBlueprint(
        task_id="zod_task_03",
        slug="zod_task_03_array_unique_by",
        title="Add selector-based uniqueness validation (`z.array(...).uniqueBy()`)",
        orthogonality_axis="collection_uniqueness",
        target_file="src/types.ts",
        target_symbol="ZodArray",
        summary=(
            "Extend `ZodArray` with `.uniqueBy(selector, message?)` to enforce that all parsed array items "
            "map to distinct keys under `selector`, reporting precise element index paths on duplicates."
        ),
        api_signature="uniqueBy<K>(selector: (item: T['_output']) => K, message?: errorUtil.ErrMessage): ZodArray<T, Cardinality>",
        behavioral_rules=[
            "Evaluate `selector(element)` sequentially across parsed array items after element schemas succeed.",
            "Track seen keys in a JavaScript `Set` using SameValueZero equality.",
            "When a duplicate key is encountered at index `i`, record a `ZodIssueCode.custom` issue at path `[i]`.",
            "Continue checking remaining elements so all duplicate indices are reported in a single `ZodError`.",
        ],
        edge_cases=[
            "Empty arrays and single-element arrays always pass `.uniqueBy()`.",
            "Supports primitive keys (`string`, `number`, `boolean`) as well as object reference keys.",
            "Preserves element transformations (e.g., `z.string().trim()`) before invoking `selector`.",
        ],
        error_semantics="Emits `ZodIssueCode.custom` with `path: [duplicateIndex]` and default message `Duplicate array element detected`.",
    ),
    FeatureBlueprint(
        task_id="zod_task_04",
        slug="zod_task_04_object_mask_keys",
        title="Add non-destructive field redaction (`z.object(...).mask()`)",
        orthogonality_axis="output_redaction",
        target_file="src/types.ts",
        target_symbol="ZodObject",
        summary=(
            "Extend `ZodObject` with `.mask(maskMap, replacement?)` so specified keys are validated normally "
            "against their field schemas and then redacted to `replacement` (default `'***'`) in the parsed output."
        ),
        api_signature="mask<M extends { [k in keyof T]?: true }>(maskMap: M, replacement?: string): ZodObject<...>",
        behavioral_rules=[
            "Validate all fields against their underlying schemas BEFORE applying masking.",
            "For every key present in the validated output where `maskMap[key] === true`, replace its output value with `replacement` (default `'***'`).",
            "Do not mutate the raw input object passed to `.parse(input)`.",
            "Optional keys omitted from input (`undefined`) remain omitted rather than injected as masked strings.",
        ],
        edge_cases=[
            "Invalid field values (e.g., wrong type on a masked field) still fail validation before masking occurs.",
            "Supports custom replacement strings such as `'[REDACTED]'` or `''`.",
            "Works alongside `.strict()`, `.passthrough()`, and `.partial()`.",
        ],
        error_semantics="Preserves all underlying field validation errors; never masks invalid field values.",
    ),
    FeatureBlueprint(
        task_id="zod_task_05",
        slug="zod_task_05_coerce_duration_ms",
        title="Add human-readable duration coercion (`z.coerce.durationMs()`)",
        orthogonality_axis="coercion_pipeline",
        target_file="src/types.ts",
        target_symbol="coerce",
        summary=(
            "Add `z.coerce.durationMs(params?)` to parse human-readable duration strings (`ms`, `s`, `m`, `h`, `d`, "
            "including compound forms like `'1h 30m'`) and finite numbers into a `ZodNumber` representing milliseconds."
        ),
        api_signature="durationMs(params?: RawCreateParams): ZodNumber",
        behavioral_rules=[
            "Accept finite non-negative numbers directly as millisecond values.",
            "Parse case-insensitive duration strings consisting of one or more `<number><unit>` tokens separated by optional whitespace, where units are `ms` (1), `s` (1000), `m` (60000), `h` (3600000), and `d` (86400000).",
            "Reject empty strings, whitespace-only strings, negative durations, unknown units, and non-string/non-number inputs.",
            "Return a standard `ZodNumber` instance so downstream `.min()`, `.max()`, and `.int()` checks compose natively.",
        ],
        edge_cases=[
            "Supports decimal values like `'1.5s'` -> `1500` and `'2.5m'` -> `150000`.",
            "Supports compound expressions like `'2h 15m 30s'` -> `8130000`.",
            "Rejects malformed inputs like `'10w'`, `'abc'`, `''`, `null`, `undefined`, or `NaN`.",
        ],
        error_semantics="Emits `ZodIssueCode.invalid_type` (expected `'number'`) when coercion fails.",
    ),
]


class TaskPlanner:
    """Produces 5 substantively distinct feature blueprints enforced across distinct orthogonality axes."""

    def __init__(self, use_llm: bool = False, model_name: str = "gemini-2.5-pro") -> None:
        self.use_llm = use_llm and bool(os.getenv("GEMINI_API_KEY"))
        self.model_name = model_name

    def generate_blueprints(self, symbols: List[ModuleSymbol], num_tasks: int = 5) -> List[FeatureBlueprint]:
        if not self.use_llm:
            return CURATED_ZOD_BLUEPRINTS[:num_tasks]

        from google import genai
        from google.genai import types

        client = genai.Client()
        symbol_summary = json.dumps([s.to_dict() for s in symbols[:30]], indent=2)
        prompt = (
            f"Design {num_tasks} substantively different feature-development tasks for colinhacks/zod.\n"
            f"1. Every task MUST be a new feature (NO bug fixes).\n"
            f"2. Each task MUST map to a distinct axis from: {ORTHOGONALITY_AXES}.\n"
            f"3. Return JSON with key 'blueprints' matching FeatureBlueprint fields.\n"
            f"AST Symbols:\n{symbol_summary}"
        )
        response = client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3,
            ),
        )
        raw = json.loads(response.text)
        seen_axes = set()
        distinct: List[FeatureBlueprint] = []
        for item in raw.get("blueprints", []):
            bp = FeatureBlueprint(**item)
            if bp.orthogonality_axis not in seen_axes:
                seen_axes.add(bp.orthogonality_axis)
                distinct.append(bp)
        return distinct[:num_tasks]
