import os
from typing import TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from openai import OpenAI, InternalServerError, RateLimitError, APIConnectionError
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception_type

load_dotenv()

T = TypeVar("T", bound=BaseModel)

RETRYABLE_ERRORS = (ServerError, InternalServerError, RateLimitError, APIConnectionError)

retry_policy = retry(
    stop=stop_after_attempt(3),
    wait=wait_random_exponential(multiplier=5, min=5, max=60),
    retry=retry_if_exception_type(RETRYABLE_ERRORS),
    reraise=True
)


class LLMService:

    def __init__(self, provider: str = "gemini"):
        self.provider = provider

        if provider == "gemini":
            self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
            self.model = os.environ["GEMINI_MODEL"]

        elif provider == "openrouter":
            self.client = OpenAI(
                api_key=os.environ["OPENROUTER_API_KEY"],
                base_url="https://openrouter.ai/api/v1",
                max_retries=0
            )
            self.model = os.environ["OPENROUTER_MODEL"]

            if not (self.model.endswith(":free") or self.model == "openrouter/free"):
                raise ValueError("Only free OpenRouter models are permitted")

        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    @retry_policy
    def generate(self, prompt: str) -> str:
        if self.provider == "gemini":
            response = self.client.models.generate_content(model=self.model, contents=prompt)
            text = response.text
        else:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            text = response.choices[0].message.content

        if not text:
            raise ValueError("Empty response from LLM")

        return text

    @retry_policy
    def generate_structured(self, prompt: str, schema: type[T]) -> T:
        if self.provider == "gemini":
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema
                )
            )
            text = response.text

        else:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "strict": True,
                        "schema": schema.model_json_schema()
                    }
                },
                extra_body={
                    "provider": {
                        "require_parameters": True
                    }
                }
            )
            text = response.choices[0].message.content

        if not text:
            raise ValueError("Empty response from LLM")

        return schema.model_validate_json(text)