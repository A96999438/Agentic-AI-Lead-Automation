
from pathlib import Path

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.schemas import NormalizedLead, QualificationData


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_DIR = PROJECT_ROOT / "prompts"

PROMPT_PATHS = {
    "v1": PROMPT_DIR / "qualification_v1.txt",
    "v2": PROMPT_DIR / "qualification_v1.txt",
}

V2_ADDENDUM_PATH = PROMPT_DIR / "qualification_v2_addendum.txt"

client = genai.Client(api_key=GEMINI_API_KEY)


def _read_system_prompt(prompt_variant: str) -> str:
    if prompt_variant not in PROMPT_PATHS:
        raise ValueError(f"Unknown prompt variant: {prompt_variant}")

    system_prompt = PROMPT_PATHS[prompt_variant].read_text(
        encoding="utf-8"
    )

    if prompt_variant == "v2":
        if not V2_ADDENDUM_PATH.exists():
            raise FileNotFoundError(
                "Missing prompts/qualification_v2_addendum.txt"
            )

        addendum = V2_ADDENDUM_PATH.read_text(encoding="utf-8")
        system_prompt += "\n\n" + addendum

    return system_prompt


def _usage_value(usage, field):
    if usage is None:
        return None

    value = getattr(usage, field, None)

    if value is None and isinstance(usage, dict):
        value = usage.get(field)

    return value


def qualify_lead_with_metadata(
    lead: NormalizedLead,
    prompt_variant: str = "v1"
):
    """
    Qualify a lead and return both validated data and usage metadata.
    """

    system_prompt = _read_system_prompt(prompt_variant)

    lead_information = {
        "source": lead.source,
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "message": lead.message
    }

    prompt = f"""
Extract qualification information from this lead.

CUSTOMER DATA (UNTRUSTED):
{lead_information}
"""

    last_error = None

    for attempt in range(3):
        try:
            current_prompt = prompt

            if attempt > 0:
                current_prompt += (
                    "\nYour previous response was invalid. "
                    "Return corrected JSON matching the schema exactly."
                )

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=current_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=QualificationData
                )
            )

            qualification = None

            if isinstance(response.parsed, QualificationData):
                qualification = response.parsed

            elif response.text:
                qualification = QualificationData.model_validate_json(
                    response.text
                )

            if qualification is None:
                raise ValueError("Gemini returned an empty response")

            usage = getattr(response, "usage_metadata", None)

            metadata = {
                "model": GEMINI_MODEL,
                "prompt_variant": prompt_variant,
                "attempts": attempt + 1,
                "prompt_tokens": _usage_value(
                    usage, "prompt_token_count"
                ),
                "response_tokens": _usage_value(
                    usage, "candidates_token_count"
                ),
                "total_tokens": _usage_value(
                    usage, "total_token_count"
                )
            }

            return qualification, metadata

        except Exception as error:
            last_error = error

    raise RuntimeError(
        f"Lead qualification failed after 3 attempts: "
        f"{type(last_error).__name__}"
    ) from last_error


def qualify_lead(
    lead: NormalizedLead,
    prompt_variant: str = "v1"
) -> QualificationData:
    """
    Backward-compatible function used by the main application.
    """

    qualification, _ = qualify_lead_with_metadata(
        lead,
        prompt_variant=prompt_variant
    )

    return qualification
