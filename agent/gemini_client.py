import json
import time
import google.generativeai as genai
from typing import Type
from pydantic import BaseModel
from config import Config

class GenericGeminiClient:
    def __init__(self, system_instruction: str, schema: Type[BaseModel]):
        if not Config.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing from .env file.")
        genai.configure(api_key=Config.GEMINI_API_KEY)

        self.schema = schema
        self.model = genai.GenerativeModel(
            model_name=Config.GEMINI_MODEL,
            system_instruction=system_instruction,
            generation_config={
                "response_mime_type": "application/json",
                "response_schema": schema,
                "temperature": 0.2
            }
        )

    def generate_structured(self, prompt: str, max_retries: int = 3) -> list:
        for attempt in range(1, max_retries + 1):
            try:
                response = self.model.generate_content(prompt)
                parsed = json.loads(response.text)
                validated = self.schema(**parsed)
                return getattr(validated, "leads", [])
            except Exception as e:
                print(f"[Gemini 3.8 Flash] Attempt {attempt} failed: {e}")
                if attempt < max_retries:
                    time.sleep(2 ** attempt)
                else:
                    return []