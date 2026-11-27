# Financial KPI Extractor

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.51-FF4B4B)
![LangChain](https://img.shields.io/badge/LangChain-1.1-green)
![Model](https://img.shields.io/badge/Model-gpt--oss--120b-purple)

**An AI-powered application that extracts structured financial data (Revenue & EPS) from unstructured news articles and earnings reports.**

## About The Project
Financial analysts often spend hours reading through earnings reports to find key metrics. This tool automates that process using **Large Language Models (LLMs)**.

The application uses **LangChain** to orchestrate the extraction pipeline. By feeding raw text (e.g., a news snippet or earnings release) into specialized **Prompt Templates**, it guides **gpt-oss-120b (via Groq)** to accurately identify and extract:

*   **Revenue:** Actual vs. Expected
*   **EPS (Earnings Per Share):** Actual vs. Expected

The data is then cleaned and visualized interactively using **Plotly**.

---
### Key Features
*   **LangChain Orchestration**: Utilizes LangChain to manage API calls and parse LLM responses into structured JSON.
*   **Prompt Engineering**: A focused prompt with a fixed set of output keys (actual and expected revenue and EPS), returned as JSON only.
*   **Dynamic Visualization:** Side-by-side bar charts for instant performance comparison.
*   **Data Export:** Download extracted results as a CSV file.
*   **Values with Units**: The prompt asks the model to return each value with its unit (million or billion).
*   **Schema Validation**: Validates every LLM response against a Pydantic model to reject malformed outputs and missing data.
---

## [Live App](https://financial-kpi-extractor.streamlit.app/)

<img width="733" height="736" alt="image" src="https://github.com/user-attachments/assets/b64e0beb-da26-4cf3-9b99-b842f2077f23" />
<img width="733" height="389" alt="image" src="https://github.com/user-attachments/assets/f82c0022-653b-4b91-bbc4-52a2c87b210e" />


----

## Project Structure
```
financial-kpi-extractor/
├── .streamlit/
│   └── config.toml      # Theme configuration (Light Mode settings)
├── main.py              # Frontend UI and visualization logic
├── data_extractor.py    # Backend LLM chain and prompt engineering
├── requirements.txt     # Python dependencies
├── eval/                # Evaluation: test sets, regex baseline, runner, results
└── README.md            # Project documentation
```
----

## Tech Stack
*   **Frontend:** [Streamlit](https://streamlit.io/) (UI/UX)
*   **Backend:** [LangChain](https://www.langchain.com/) (LLM Orchestration)
*   **AI Model:** gpt-oss-120b via [Groq API](https://groq.com/) (originally Llama 3.3 70B; migrated after Groq retired it in Aug 2026)
*   **Data Viz:** Plotly & Pandas
*   **Language:** Python
---

## How It Works

1. User pastes financial news text  
2. `data_extractor.extract()` sends prompt → Groq (gpt-oss-120b)
3. LangChain returns structured KPIs in JSON  
4. Streamlit displays:
   - A table  
   - Interactive bar charts  
   - CSV download option  


## Architecture

```mermaid
flowchart LR
    User["User"] -->|"Pastes article"| UI["Streamlit UI<br/>main.py"]
    UI --> Extract["extract()<br/>data_extractor.py"]
    Extract --> Prompt["Prompt<br/>4 KPI fields, null if not stated"]
    Prompt --> Groq["Groq LLM<br/>gpt-oss-120b"]
    Groq --> Parser["JSON parser"]
    Parser --> Schema["Pydantic schema<br/>FinancialKPIs"]
    Schema -->|"4 validated fields"| Output["Table, Plotly charts, CSV"]
    Output --> User
    Parser -.->|"Invalid JSON"| Error["Clear error in the UI"]
    Schema -.->|"Wrong shape or no KPIs"| Error
```

## Evaluation

I measured the extractor against hand-labeled earnings snippets with known answers, and compared it with a simple regex baseline.

- **Test data:** 24 invented earnings snippets with common traps (GAAP vs. adjusted EPS, prior-year figures, losses, mixed units, numbers in words). 14 form a dev set; 10 form a held-out set written after the regex rules were frozen.
- **Scoring:** correct = within 1% (EPS: within $0.01). An empty answer is correct only when the article doesn't state the value.

**Held-out results (gpt-oss-120b, Nov 2026)**

| Field | Regex baseline | LLM |
|---|---|---|
| Revenue actual | 9/10 | 10/10 |
| Revenue expected | 6/10 | 10/10 |
| EPS actual | 8/10 | 8/10 |
| EPS expected | 9/10 | 9/10 |
| **All fields** | **80%** | **92%** |

On the dev set: regex 84%, LLM 95%.


Contact

Ashita C

[LinkedIn Profile](https://www.linkedin.com/in/ashita-chandnani/)
