
from pathlib import Path

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.schemas import NormalizedLead, QualificationData


client = genai.Client(api_key=GEMINI_API_KEY)

PROMPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "prompts"
    / "qualification_v1.txt"
)


def qualify_lead(lead: NormalizedLead) -> QualificationData:

    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")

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

    # Retry malformed or invalid structured responses
    for attempt in range(3):

        try:
            current_prompt = prompt

            if attempt > 0:
                current_prompt += (
                    "\nYour previous response was invalid. "
                    "Return a corrected response matching "
                    "the required schema exactly."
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

            # Prefer SDK's parsed structured response
            if isinstance(response.parsed, QualificationData):
                return response.parsed

            # Validate the returned JSON ourselves
            if response.text:
                return QualificationData.model_validate_json(
                    response.text
                )

            raise ValueError("Gemini returned an empty response")

        except Exception as error:
            last_error = error

    raise RuntimeError(
        f"Lead qualification failed after 3 attempts: "
        f"{type(last_error).__name__}"
    ) from last_error
