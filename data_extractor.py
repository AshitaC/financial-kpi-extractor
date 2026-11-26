import os
from typing import Optional

from dotenv import load_dotenv
from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, ValidationError, field_validator

load_dotenv()

# Originally Llama 3.3 70B; switched to gpt-oss-120b after Groq retired Llama 3.3 (Aug 2026)
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
llm = ChatGroq(model_name=MODEL_NAME, temperature=0)


# ---- OUTPUT SCHEMA ----
class FinancialKPIs(BaseModel):
    """The contract for every extraction: exactly these four fields.
    Each value is text with its unit (e.g. "25.18 billion"), or None if not stated."""
    revenue_actual: Optional[str] = None
    revenue_expected: Optional[str] = None
    eps_actual: Optional[str] = None
    eps_expected: Optional[str] = None

    @field_validator("*", mode="before")
    @classmethod
    def clean_value(cls, value):
        # Treat empty or "null"-like answers as missing; keep numbers as text.
        if value is None or str(value).strip().lower() in {"", "null", "none", "n/a"}:
            return None
        if isinstance(value, (dict, list)):
            raise ValueError("expected a single value, got a nested object")
        return str(value).strip()


# ---- PROMPT ----
PROMPT = PromptTemplate.from_template('''
From the below news article, extract revenue and eps in JSON format containing the
following keys: 'revenue_actual', 'revenue_expected', 'eps_actual', 'eps_expected'.

Each value should have a unit such as million or billion.
Use null for any value that is not stated in the article. Never guess.

Only return the valid JSON. No preamble.

Article
=======
{article}
''')

parser = JsonOutputParser()


# Extract revenue and EPS (actual vs. expected) from article text with an LLM,
# then validate the reply against the FinancialKPIs schema.
def extract(article_text):
    response = (PROMPT | llm).invoke({"article": article_text})

    try:
        raw = parser.parse(response.content)
    except OutputParserException:
        raise OutputParserException(
            "The model's reply was not valid JSON, so the KPIs could not be extracted. Please try again."
        )

    try:
        kpis = FinancialKPIs.model_validate(raw)
    except ValidationError as e:
        raise ValueError(f"The model's reply did not match the expected fields: {e.errors()[0]['msg']}")

    result = kpis.model_dump()
    if all(v is None for v in result.values()):
        raise ValueError("No revenue or EPS figures were found in this text.")
    return result
