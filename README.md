# Marseille Data Analyst: an LLM agent that writes, runs and verifies pandas code

[![tests](https://github.com/davidcakposse-create/marseille-data-analyst/actions/workflows/tests.yml/badge.svg)](https://github.com/davidcakposse-create/marseille-data-analyst/actions/workflows/tests.yml) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Answers quantitative questions about the Marseille property market (for example *"What is the median price per m² of flats in the 8th arrondissement in 2024?"*) without letting the language model invent numbers: the model writes the analysis code, the code runs on the real data, independent checks verify the result, and the model fixes its code when a check fails.

*M2 Data Science project, course "Large Language Models in Data Science", Aix-Marseille University, December 2026 (2 days). The detailed documentation is in French: [README.fr.md](README.fr.md).*

## Data

French open data **DVF** (*Demandes de valeurs foncières*, data.gouv.fr), restricted to Marseille, 2021 to 2025: **198,722 rows, 91,310 sales**, stored as Parquet. The main trap is handled explicitly: one sale can span several rows (flat, cellar, parking space) with the price repeated on each row.

## How it works

1. Gemini receives the question, the data schema and the definitions, and writes a pandas function `analyse(df)` (structured JSON output). The function returns the value, the list of sales used and the filters applied.
2. The code runs in a **separate process with a 30 s time limit**.
3. **Five checks in plain Python, without the model:** each sale counted once; the listed sales match the announced filters and property type; no matching sale is missing; the statistic recomputed on the listed sales gives the same value; the value is plausible.
4. If a check fails, the problem (with example rows) is sent back to the model, which corrects its code (at most 3 attempts).
5. The user gets the answer, a chart and the full trace of the computation, or a clear message when the result could not be verified.

## Evaluation

Three systems on the same questions, same model, temperature 0, reference answers computed before running the systems:

| System | Correct (test set, 10 questions) |
|---|---|
| Model alone (answers from memory) | 2/10 |
| Code written once, no correction | 8/10 (5 would pass the checks) |
| **Full loop (code, checks, correction)** | **8/10, 7 verified, 0 verified-but-wrong**, 13 s on average |

On a second set of 12 questions: 9/12 correct, with 2 answers verified but wrong, reported as such. Accuracy, total time and token usage are logged for every run in `reports/`.

## Stack

Python, pandas, PyArrow, Gemini API (structured output), Streamlit, matplotlib, pytest.

## Running

```bash
pip install -r requirements.txt
cp .env.example .env          # add a Gemini API key
python -m src.prepare_data    # download and prepare DVF (see data/README.md)
streamlit run app.py
```

## Layout

```
app.py         Streamlit interface
src/           agent loop, LLM calls, sandboxed runner, checks, baselines, evaluation
tests/         pytest suite
reports/       results and execution traces
```
