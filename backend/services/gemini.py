
import os
import time
import random

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from config import GEMINI_API_KEY, MODEL_NAME

_client = genai.Client(api_key=GEMINI_API_KEY)

RETRYABLE = {429, 500, 502, 503, 504}

# Read fallback models from Cloud Run environment variables
FALLBACK_MODELS = [
    model.strip()
    for model in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",")
    if model.strip()
]

# Primary model first, followed by fallback models.
# Remove duplicates while preserving order.
MODELS = list(dict.fromkeys([MODEL_NAME, *FALLBACK_MODELS]))

MAX_ATTEMPTS = 3
BASE_DELAY = 2
MAX_DELAY = 15


def generate_structured(
    prompt: str,
    system: str,
    schema,
    *,
    temperature: float,
    max_tokens: int,
    thinking: str
):
    last_error = None

    for model in MODELS:
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = _client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system,
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=temperature,
                        max_output_tokens=max_tokens,
                        thinking_config=types.ThinkingConfig(
                            thinking_level=thinking
                        ),
                    ),
                )

                if response.parsed is None:
                    raise ValueError(
                        "Model tidak mengembalikan JSON yang valid."
                    )

                return response.parsed

            except genai_errors.APIError as e:
                last_error = e
                code = getattr(e, "code", None)

                # Don't retry permanent errors.
                if code not in RETRYABLE:
                    raise

                # Move to the next model after exhausting retries.
                if attempt == MAX_ATTEMPTS - 1:
                    print(
                        f"[Gemini] Model {model} failed after "
                        f"{MAX_ATTEMPTS} attempts. "
                        f"Trying fallback if available. Error: {code}"
                    )
                    break

                # Exponential backoff with random jitter.
                delay = min(
                    MAX_DELAY,
                    BASE_DELAY * (2 ** attempt)
                ) + random.uniform(0, 1)

                print(
                    f"[Gemini] Model {model} returned {code}. "
                    f"Retry {attempt + 1}/{MAX_ATTEMPTS - 1} "
                    f"in {delay:.1f}s"
                )

                time.sleep(delay)

    # All models failed.
    if last_error:
        raise last_error

    raise RuntimeError("No Gemini models configured.")

def generate_text(prompt: str, system: str, *, temperature=0.4, max_tokens=1000):
    last_error = None

    for model in MODELS:
        for attempt in range(MAX_ATTEMPTS):
            try:
                response = _client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system,
                        temperature=temperature,
                        max_output_tokens=max_tokens,
                    ),
                )

                if not response.text:
                    raise ValueError("Gemini returned an empty explanation.")

                return response.text.strip()

            except genai_errors.APIError as e:
                last_error = e
                if getattr(e, "code", None) not in RETRYABLE:
                    raise

                if attempt < MAX_ATTEMPTS - 1:
                    delay = min(MAX_DELAY, BASE_DELAY * (2 ** attempt))
                    time.sleep(delay + random.uniform(0, 1))

    if last_error:
        raise last_error

    raise RuntimeError("No Gemini models configured.")
