
from google import genai

from app.config import GEMINI_API_KEY, GEMINI_MODEL


# Create Gemini client
client = genai.Client(
    api_key=GEMINI_API_KEY
)


def test_gemini_connection():

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Reply with exactly: Gemini connection successful!"
    )

    print("\nGemini Response:")
    print(response.text)


if __name__ == "__main__":
    test_gemini_connection()
