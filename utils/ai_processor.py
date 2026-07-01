"""
utils/ai_processor.py
----------------------
Responsible for talking to the Groq API (https://console.groq.com).

It takes the merged text from both PDFs (inspection + thermal), builds a
carefully structured prompt, sends it to a Groq-hosted LLM (e.g.
llama-3.3-70b-versatile), and parses the JSON response back into a Python
dictionary that report_generator.py / pdf_report_generator.py can turn
into a Word / PDF document.

>>> Where to put your API key: see config.py / .env file (GROQ_API_KEY). <<<
"""

import json
import re

from groq import Groq

import config


# ---------------------------------------------------------------------------
# Prompt template
# ---------------------------------------------------------------------------
# This prompt is the heart of the system. It tells the AI exactly what
# sections to produce, and — critically — tells it NOT to invent facts.
SYSTEM_PROMPT = (
    "You are an expert building inspection analyst. You always respond with "
    "STRICT, VALID JSON ONLY — no markdown, no code fences, no commentary, "
    "no text before or after the JSON object."
)

PROMPT_TEMPLATE = """
You will be given the raw extracted text of TWO documents:

1. INSPECTION REPORT TEXT (site observations and issue descriptions)
2. THERMAL REPORT TEXT (temperature readings and thermal findings)

Your job is to combine both documents into ONE structured "Detailed
Diagnostic Report" (DDR), written in simple, client-friendly English.

STRICT RULES (follow these exactly):
- Do NOT invent any facts, numbers, or findings that are not present in
  the text below.
- If a piece of information is missing, write "Not Available".
- If the Inspection Report and Thermal Report disagree about something,
  explicitly mention the conflict instead of picking one side silently.
- Do not repeat the same observation twice (merge duplicates).
- Avoid technical jargon where possible; explain things simply.
- Base every statement strictly on the text provided below.

Return your answer as STRICT JSON ONLY (no markdown, no commentary, no
```json fences), using exactly this structure:

{{
  "property_issue_summary": "string",
  "area_wise_observations": [
    {{
      "area_name": "string (e.g. Roof, Kitchen Wall, Bathroom Ceiling)",
      "observation": "string describing what was found in this area",
      "thermal_finding": "string describing related thermal/temperature data, or 'Not Available'"
    }}
  ],
  "probable_root_cause": "string",
  "severity_assessment": "string that includes the severity level (Low/Medium/High/Critical) AND the reasoning behind it",
  "recommended_actions": ["string", "string", "..."],
  "additional_notes": "string",
  "missing_or_unclear_information": "string (explicitly say 'Not Available' if nothing is missing)"
}}

For "area_name" in area_wise_observations, try to reuse the same area
names that appear in the inspection text (e.g. "Roof", "Living Room",
"Bathroom") so that related images can later be matched to the correct
section.

--- INSPECTION REPORT TEXT START ---
{inspection_text}
--- INSPECTION REPORT TEXT END ---

--- THERMAL REPORT TEXT START ---
{thermal_text}
--- THERMAL REPORT TEXT END ---

Remember: respond with JSON ONLY, matching the structure above exactly.
"""


def _get_client() -> Groq:
    """Create a Groq client using the API key from config.py / .env."""
    if not config.GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Please add it to your .env file. "
            "Get a free key from https://console.groq.com/keys"
        )
    return Groq(api_key=config.GROQ_API_KEY)


def _extract_json(raw_text: str) -> dict:
    """
    LLMs sometimes wrap JSON in markdown fences or add stray text.
    This function pulls out the first valid JSON object from the response.
    """
    # Remove markdown code fences if present.
    cleaned = re.sub(r"```json|```", "", raw_text).strip()

    # Try direct parse first.
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Fallback: find the outermost { ... } block and try again.
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ValueError(f"AI response was not valid JSON: {exc}")

    raise ValueError("AI response did not contain any JSON object.")


def _call_groq(client: Groq, prompt: str) -> str:
    """
    Call the Groq chat completion endpoint. We first try native JSON mode
    (response_format={"type": "json_object"}), which some Groq models
    support for guaranteed-valid JSON. If the selected model rejects that
    parameter, we transparently retry without it.
    """
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]

    try:
        completion = client.chat.completions.create(
            model=config.GROQ_MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=4096,
            response_format={"type": "json_object"},
        )
        return completion.choices[0].message.content
    except Exception:
        # Some models / older Groq accounts don't support response_format.
        # Retry once without it before giving up.
        completion = client.chat.completions.create(
            model=config.GROQ_MODEL,
            messages=messages,
            temperature=0.2,
            max_tokens=4096,
        )
        return completion.choices[0].message.content


def generate_ddr_content(inspection_text: str, thermal_text: str) -> dict:
    """
    Send the merged inspection + thermal text to Groq and return the
    parsed DDR content as a Python dictionary.

    Args:
        inspection_text: Extracted text from the Inspection Report PDF.
        thermal_text: Extracted text from the Thermal Report PDF.

    Returns:
        A dict matching the JSON structure described in PROMPT_TEMPLATE.

    Raises:
        ValueError: if the API key is missing, the API call fails, or the
                    response cannot be parsed into the expected structure.
    """
    client = _get_client()

    prompt = PROMPT_TEMPLATE.format(
        inspection_text=inspection_text[:30000],  # keep prompt size sane
        thermal_text=thermal_text[:30000],
    )

    try:
        raw_text = _call_groq(client, prompt)
    except Exception as exc:
        raise ValueError(f"Groq API call failed: {exc}")

    if not raw_text or not raw_text.strip():
        raise ValueError("Groq returned an empty response.")

    ddr_data = _extract_json(raw_text)

    # Fill in any missing top-level keys with safe defaults so that
    # the review page and report builders never crash on a partial
    # AI response.
    defaults = {
        "property_issue_summary": "Not Available",
        "area_wise_observations": [],
        "probable_root_cause": "Not Available",
        "severity_assessment": "Not Available",
        "recommended_actions": [],
        "additional_notes": "Not Available",
        "missing_or_unclear_information": "Not Available",
    }
    for key, default_value in defaults.items():
        ddr_data.setdefault(key, default_value)

    return ddr_data
