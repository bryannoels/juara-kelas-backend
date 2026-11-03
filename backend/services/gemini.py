from google import genai
from google.genai import types

from config import GEMINI_API_KEY, MODEL_NAME

_client = genai.Client(api_key=GEMINI_API_KEY)


def generate_structured(prompt: str, system: str, schema, *, temperature: float, max_tokens: int, thinking: str):
    response = _client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=temperature,
            max_output_tokens=max_tokens,
            thinking_config=types.ThinkingConfig(thinking_level=thinking),
        ),
    )
    if response.parsed is None:
        raise ValueError("Model tidak mengembalikan JSON yang valid.")
    return response.parsed