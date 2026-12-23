from pydantic import BaseModel

from backend.services.llm_service import LLMService


class TestResult(BaseModel):
    passed: bool
    score: int
    explanation: str


def main():
    llm = LLMService(provider="openrouter")

    prompt = """
    Authoritative product warranty: 5 years.
    Generated product claim: The product has a 10-year warranty.

    Evaluate the factual accuracy of the claim.
    Return a score between 0 and 10.
    """

    result = llm.generate_structured(prompt=prompt, schema=TestResult)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()