"""Stage 1: one call to the model, to prove your key and setup work."""
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()  # reads GEMINI_API_KEY from your .env file
client = genai.Client()
model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

response = client.models.generate_content(
    model=model,
    contents="Explain what an AI agent is in two sentences.",
)
print(response.text)
