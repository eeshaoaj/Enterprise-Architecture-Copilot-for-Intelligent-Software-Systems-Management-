# Architecture Copilot — APMv3

An AI-powered **Application Portfolio Management (APM)** assistant built on the **Azure OpenAI Responses API** with Pydantic structured output. Accepts natural-language queries and returns structured CSV artefacts: capability maps, APM mappings, and portfolio assessments.

Companion implementation for the ICSE paper: *"Architecture Copilot: Agentic AI for Enterprise Application Portfolio Modelling"*

---

## Architecture

```
User Query
    │
    ▼
Orchestration Agent  ← entry point for every query
    │
    ▼
Entity Agent         ← extracts: industry, region, artefact, activity, levels
    │
    ▼
Orchestration Agent  ← routes to specialist
    │
    ├──► Capability Agent    CAPABILITY_ONLY
    ├──► APM Agent           APM_ACTIVITY
    │      budgeting | rationalization | lifecycle | mapping
    └──► Assessment Agent    ASSESSMENT_ACTIVITY
           inventory | scoring | gaps | redundancy
```

If a specialist needs application data not supplied in the original query, the system prompts the user and re-routes using cached context — the Entity Agent is not called again.

---

## Tech Stack

- **Azure OpenAI Responses API** — `client.responses.create` for all LLM inference
- **Pydantic v2** — structured JSON output via `output_type` (`EntityResult`, `RouteResult`)
- **Flask** — web UI server
- **sentence-transformers** — SBERT cosine similarity evaluation (all-MiniLM-L6-v2)

---

## Setup

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
AZURE_ENDPOINT=https://<your-resource>.openai.azure.com/openai/v1
OPENAI_API_KEY=<your-azure-api-key>
MODEL_NAME=gpt-5.4-1
FLASK_SECRET_KEY=<random-secret>
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
```

---

## Running

```bash
# Web UI
python app.py
# → http://localhost:5000

# CLI
python main.py
```

For APM or Assessment tasks, include application data under an `Applications:` header in your query.

---

## Agents

| Agent | Output type | Output |
|-------|-------------|--------|
| `EntityAgent` | `output_type=EntityResult` | JSON: industry, region, artefact, activity, levels |
| `OrchestrationAgent` | `output_type=RouteResult` | JSON: route, reasoning |
| `CapabilityAgent` | text | CSV: Level, Capability, Parent, Description |
| `APMAgent` | text | CSV: Capability Name, Application Name |
| `AssessmentAgent` | text | CSV: Capability, Application Name, Redundancy, Recommendation |

Assessment recommendations use the **TIME framework** (Gartner):

| Label | Meaning |
|-------|---------|
| Tolerate | Maintain in current state |
| Invest | Target for enhancement or expansion |
| Migrate | Plan for replacement |
| Eliminate | Schedule for decommissioning |

Input scoring scales accepted by AssessmentAgent:

| Field | Scale |
|-------|-------|
| Functional fit | Perfect › Appropriate › Insufficient |
| Technical fit | Fully Appropriate › Adequate › Unreasonable |
| Business criticality | Mission Critical › Business Critical › Business Operational › Administrative Service |
| Lifecycle | Active \| Planned \| Retired \| End of Life |

---

## Project Structure

```
APMv3/
├── agents/
│   ├── base_agent.py          # BaseAgent: Azure OpenAI client, _strict_schema()
│   ├── entity_agent.py        # EntityAgent + EntityResult schema
│   ├── orchestration.py       # OrchestrationAgent + RouteResult schema
│   ├── capability_agent.py    # Capability map generation
│   ├── apm_agent.py           # APM mapping
│   └── assessment_agent.py    # Portfolio assessment (TIME framework)
├── schemas/
│   └── models.py              # WorkflowResult pydantic model
├── utils/
│   └── helpers.py             # has_section, extract_section, clean_csv_output
├── templates/
│   └── index.html             # Single-page web UI
├── data/
│   ├── ground_truth_insurance_APQC.csv   # 59-app synthetic insurance dataset
│   └── ground_truth_BIAN_banking.csv     # 40-app banking dataset (BIAN V9.1)
├── queries/
│   ├── query1_insurance.txt              # Ready-to-paste Query 1 — insurance
│   ├── query1_banking.txt                # Ready-to-paste Query 1 — banking
│   └── enrich_for_q2.py                  # Merges S1 output + GT scores for Query 2
├── results/                              # Evaluation outputs (gitignored)
├── main.py                    # CLI entry point + run_workflow()
├── app.py                     # Flask web server
├── config.py                  # Environment config
├── evaluate.py                # APMBench evaluation script (SBERT)
├── plot_fig11.py              # Fig. 11 generation script
└── requirements.txt
```

---

## Evaluation — APMBench

Scores pre-generated agent outputs against two expert-validated datasets across insurance and banking industries. Matching is by **application name** — no app IDs required.

### Datasets

| Key | Apps | Description |
|-----|------|-------------|
| `ins` | 59 | Synthetic insurance portfolio — expert-curated capability map and TIME labels |
| `bank` | 40 | Banking portfolio — ground truth aligned to BIAN Service Landscape V9.1 |

### Workflow

**Step 1 — Run Query 1** (Capability Map + Mapping)

Paste `queries/query1_insurance.txt` or `queries/query1_banking.txt` into the web UI.
Save the CSV output as `results/ins_mapping.csv` or `results/bank_mapping.csv`.

**Step 2 — Prepare Query 2 input**

```bash
python queries/enrich_for_q2.py --s1 results/ins_mapping.csv --dataset ins
# → writes queries/query2_ins_enriched.txt

python queries/enrich_for_q2.py --s1 results/bank_mapping.csv --dataset bank
# → writes queries/query2_bank_enriched.txt
```

Paste into the web UI. Save output as `results/ins_assessment.csv` or `results/bank_assessment.csv`.

**Step 3 — Evaluate**

```bash
# Single run
python evaluate.py --dataset ins  --s1 results/ins_mapping.csv  --s2 results/ins_assessment.csv
python evaluate.py --dataset bank --s1 results/bank_mapping.csv --s2 results/bank_assessment.csv

# 3 runs → mean ± stdev
python evaluate.py --dataset ins \
  --s1 results/ins_mapping_r1.csv results/ins_mapping_r2.csv results/ins_mapping_r3.csv \
  --s2 results/ins_assessment_r1.csv results/ins_assessment_r2.csv results/ins_assessment_r3.csv

python evaluate.py --dataset bank \
  --s1 results/bank_mapping_r1.csv results/bank_mapping_r2.csv results/bank_mapping_r3.csv \
  --s2 results/bank_assessment_r1.csv results/bank_assessment_r2.csv results/bank_assessment_r3.csv
```

### Metrics

| System | Metric | Description |
|--------|--------|-------------|
| S1 | Task Completion | % of apps mapped to ≥1 capability in valid CSV output |
| S1 | Semantic Match | % of mapped apps with SBERT cosine similarity ≥ 0.6 against GT |
| S1 | Mean Similarity | Average SBERT cosine score across all mapped apps |
| S2 | Task Completion | % of apps with both a redundancy flag AND actionable recommendation |
| S2 | Rec Accuracy | % of TIME labels matching GT exactly |
| S2 | Macro F1 | Unweighted mean F1 across Tolerate/Invest/Migrate/Eliminate — accounts for class imbalance |

### Output files (in `results/`)

| File | Contents |
|------|----------|
| `eval_s1_runs.csv` | Per-app capability match scores (all runs) |
| `eval_s2_runs.csv` | Per-app TIME recommendation scores (all runs) |
| `eval_confusion.csv` | Per-class Precision / Recall / F1 |
| `eval_summary.csv` | Aggregated metrics table |

---

## Known Issues & Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `400 Missing text.format.name` | Responses API requires `name` at the format level | Fixed in `base_agent.py` |
| `400 additionalProperties required` | OpenAI strict mode requires `additionalProperties: false` + all properties in `required` | Fixed via `_strict_schema()` in `base_agent.py` |
| Assessment agent returns header only | Prompt referenced `Low/Medium/High` but data uses `Perfect/Appropriate/Insufficient` | Fixed scoring scales in `assessment_agent.py` |
| Stale `.pyc` after edits | Python loads cached bytecode | Run `Get-ChildItem -Recurse -Filter __pycache__ \| Remove-Item -Recurse -Force` before restarting |
