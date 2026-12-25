import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# Load environment variables
load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY not found in .env")


# Initialize Gemini client
client = genai.Client(api_key=api_key)


# Discover available models
print("Available text generation models:\n")

for model in client.models.list():

    if "generateContent" in (
        model.supported_actions or []
    ):
        print(model.name)

print("\nGemini API connection successful!")

response = client.models.generate_content(
    model=os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    ),
    contents="Reply with exactly: Twiggy Genie AI is ready"
)

print(response.text)