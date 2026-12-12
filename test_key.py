from google import genai
from config import Config

print(f"Checking API Key: {Config.GEMINI_API_KEY[:8]}... (length: {len(Config.GEMINI_API_KEY)})")

if not Config.GEMINI_API_KEY or "YourActualKey" in Config.GEMINI_API_KEY:
    print("\n[ERROR] You still have the placeholder text! Paste your real key from aistudio.google.com into .env")
    exit(1)

client = genai.Client(api_key=Config.GEMINI_API_KEY)
try:
    response = client.models.generate_content(
        model=Config.GEMINI_MODEL,
        contents="Respond with only the word: CONNECTED"
    )
    print("\n====================================")
    print("SUCCESS! Google AI Studio Response:", response.text.strip())
    print("====================================")
except Exception as e:
    print("\n[FAILED] Google rejected the key:")
    print(e)