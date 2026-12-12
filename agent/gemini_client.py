import json
import time
from typing import Type
from pydantic import BaseModel
from google import genai
from google.genai import types
from config import Config

class GenericGeminiClient:
    def __init__(self, system_instruction: str, schema: Type[BaseModel]):
        if not Config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing from .env file.")
            
        # Initialize official Google GenAI client
        self.client = genai.Client(api_key=Config.GEMINI_API_KEY)
        self.system_instruction = system_instruction
        self.schema = schema

    def generate_structured(self, prompt: str, max_retries: int = 3) -> list:
        for attempt in range(1, max_retries + 1):
            try:
                response = self.client.models.generate_content(
                    model=Config.GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=self.system_instruction,
                        response_mime_type="application/json",
                        response_schema=self.schema,
                        temperature=0.2,
                    ),
                )
                parsed = json.loads(response.text)
                validated = self.schema(**parsed)
                return getattr(validated, "leads", [])
            except Exception as e:
                print(f"[Gemini 3.8 Flash] Attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    time.sleep(2 ** attempt)
                else:
                    return []