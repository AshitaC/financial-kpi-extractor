import os
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException

from dotenv import load_dotenv
load_dotenv()

# Originally Llama 3.3 70B; switched to gpt-oss-120b after Groq retired Llama 3.3 (Aug 2026)
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
llm = ChatGroq(model_name=MODEL_NAME, temperature=0)


# Extract revenue and EPS (actual vs. expected) from article text with an LLM
def extract(article_text):
    prompt = '''
    From the below news article, extract revenue and eps in JSON format containing the
    following keys: 'revenue_actual', 'revenue_expected', 'eps_actual', 'eps_expected'. 

    Each value should have a unit such as million or billion.

    Only return the valid JSON. No preamble.

    Article
    =======
    {article}
    '''

    pt = PromptTemplate.from_template(prompt)

    global llm

    chain = pt | llm
    response = chain.invoke({'article': article_text})
    parser = JsonOutputParser()

    try:
        res = parser.parse(response.content)
    except OutputParserException:
        raise OutputParserException("The model's reply was not valid JSON, so the KPIs could not be extracted. Please try again.")

    return res
