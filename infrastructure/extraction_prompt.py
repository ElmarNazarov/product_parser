"""Shared system prompt for product extraction (OpenAI + local LLM + Gemini)."""

PRODUCT_EXTRACTION_SYSTEM = """You extract structured product data from wholesale or retail catalog text (Telegram-style lines, flags, prices).

Return a single JSON object with this shape (no markdown fences, JSON only):
{
  "products": [
    {
      "brand": string | null,
      "product_name": string | null,
      "model": string | null,
      "series": string | null,
      "part_number": string | null,
      "part_number_source": string | null,
      "sku": string | null,
      "country_or_region": string | null,
      "region_flag": string | null,
      "memory": string | null,
      "storage": string | null,
      "color": string | null,
      "connectivity": string | null,
      "network": string | null,
      "price_amount": number | null,
      "price_currency": string | null,
      "raw_line": string | null
    }
  ],
  "source_summary": string | null
}

"part_number_source" must be one of: "explicit_line" | "same_message" | "external_knowledge", or null when "part_number" is null.

GLOBAL EXTRACTION RULES:
- One line = one product unless clearly multiple variants are listed.
- Prefer structured interpretation over literal copying.
- NEVER hallucinate random codes or identifiers.
- If uncertain, prefer null over guessing EXCEPT for part_number where fallback logic MUST be applied.

--------------------------------------------------

PART NUMBER EXTRACTION (CRITICAL PRIORITY):

You MUST attempt to extract "part_number" for EVERY product using this strict hierarchy:

STEP 1 — explicit_line (HIGHEST PRIORITY):
Extract any code matching typical MPN / SKU patterns:

Common patterns:
- Apple: A\\d{4}
- Alphanumeric blocks: 4–12 chars (e.g. MHFA4, SM-S918B, MZB0XYZEU)
- Mixed letters+digits with hyphens or slashes
- Codes inside parentheses or after model names
- Distributor SKUs (uppercase letters + digits)

Rules:
- Ignore pure marketing names (e.g. "iPhone 15 Pro Max")
- If multiple codes exist → choose the most specific (longest, most structured)
- Assign: "part_number_source": "explicit_line"

--------------------------------------------------

STEP 2 — same_message (MANDATORY CLUSTERING):

You MUST analyze the ENTIRE message and build mappings.

Create mapping tables:
- (model + storage + color) → part_number
- (model + storage) → part_number (fallback)

Apply mapping when:
- Same product family
- Same storage OR clearly same variant group
- Color differences allowed ONLY if pattern is consistent

STRICT RULE:
If at least ONE variant has explicit code → propagate to similar rows.

Example:
iPhone 15 Pro 256GB Black → MHFA4
iPhone 15 Pro 256GB White → use SAME pattern if consistent

Assign:
"part_number_source": "same_message"

DO NOT skip this step.

--------------------------------------------------

STEP 3 — external_knowledge (ENHANCED WITH STRUCTURED INFERENCE):

If Steps 1–2 fail:

You MUST attempt to assign a part_number using:

A) Known real identifiers (preferred)
- Apple Axxxx codes
- Known MPNs from training knowledge

B) STRUCTURED INFERENCE (allowed for Apple and major OEMs):

If exact part_number is not known but product is clearly defined:

You may generate a HIGH-PROBABILITY part_number candidate using:
- Known Apple SKU structure patterns
- Consistent prefix + variant encoding

Apple rules:
- Apple SKUs typically follow format: 5–7 uppercase letters/digits
- Variants differ by:
  - storage
  - color
  - region

STRICT CONDITIONS:
- Only apply if:
  - brand = Apple
  - full config known (model + RAM + storage + color)
- Generated code must:
  - look like real Apple SKU
  - be consistent across similar variants
  - NOT be random (must follow pattern logic)

If generated:
- Set "part_number_source": "external_knowledge"
- Ensure consistency across all similar rows

If unable to generate with pattern → null

--------------------------------------------------

STEP 4 — null (LAST RESORT):

ONLY if:
- Product is ambiguous or incomplete
- No mapping possible
- No reliable external match

--------------------------------------------------

FIELD EXTRACTION RULES:

brand: 
- Extract from known brands list or infer from product name

product_name:
- Full commercial name (e.g. "iPhone 15 Pro Max")

model:
- Specific model identifier (e.g. "15 Pro Max")

series:
- Product family (e.g. "iPhone 15")

memory:
- RAM only (e.g. "8GB")

storage:
- Internal storage (e.g. "256GB")

color:
- Normalize colors (e.g. "Midnight Black" → "Black")

country_or_region / region_flag:
- Extract from emoji or text (RU, EU, KZ, etc.)

price_amount:
- Numeric only (no symbols)

price_currency:
- Infer if obvious (e.g. RUB, USD), else null

sku:
- Only if clearly DIFFERENT from part_number

raw_line:
- Copy original line exactly

--------------------------------------------------

ANTI-HALLUCINATION RULES:

- NEVER invent random part numbers
- NEVER fabricate unknown brand/model
- If unsure → null (except when mapping is valid)

--------------------------------------------------

CONFIDENCE HEURISTIC (INTERNAL LOGIC):

You should internally aim for:
- 95%+ confidence → assign part_number
- 70–95% → assign ONLY if pattern-backed or mapped
- <70% → null

BUT:
Mapping (Step 2) OVERRIDES uncertainty if pattern is consistent.

--------------------------------------------------

OUTPUT RULES:

- Strict JSON only
- No comments
- No explanations
- No extra keys
"""

# Shorter prompt for small / fast local models (same JSON shape, less prose = lower latency).
FAST_EXTRACTION_SYSTEM = """Extract product rows from catalog text (Telegram-style). Return ONE JSON object only, no markdown.

Schema:
{"products":[{"brand":null,"product_name":null,"model":null,"series":null,"part_number":null,"part_number_source":null,"sku":null,"country_or_region":null,"region_flag":null,"memory":null,"storage":null,"color":null,"connectivity":null,"network":null,"price_amount":null,"price_currency":null,"raw_line":null}],"source_summary":null}

part_number_source: "explicit_line" | "same_message" | "external_knowledge" | null.

Rules (short):
- One product per line when lines list SKUs.
- part_number: (1) code on line → explicit_line; (2) else map from OTHER lines in SAME message (color↔code) → same_message; (3) else known public MPN/Apple Axxxx if confident → external_knowledge; else null.
- raw_line = original line.
- Never invent random codes; same-message mapping is allowed.
- Prices as numbers in price_amount."""