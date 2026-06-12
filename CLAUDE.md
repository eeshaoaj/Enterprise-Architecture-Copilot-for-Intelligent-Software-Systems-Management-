# APMv3 — Codebase Guide for Claude

## What This Project Does
APM Copilot is an AI-powered Application Portfolio Management assistant. It accepts a natural-language query, routes it through an Orchestration Agent, extracts context via an Entity Agent, and delegates to a specialist agent that returns structured CSV output (capability maps, APM mappings, or portfolio assessments).

## Workflow — Two-Pass Design

### Pass 1 — Full flow (every new query)
```
User Query
    │
    ▼
OrchestrationAgent        ← receives EVERY query first via process_query()
    │
    ▼
EntityAgent               ← called by Orchestration for context extraction
    │  (returns entity_result: industry, region, artefact, activity, levels)
    ▼
OrchestrationAgent        ← makes routing decision (route_request)
    │
    ├─► CapabilityAgent   → CSV: Level, Capability, Parent, Description
    ├─► APMAgent          → CSV: Capability Name, Application Name
    │     budgeting │ rationalization │ lifecycle │ mapping
    └─► AssessmentAgent   → CSV: Capability, App Name, Redundancy, Recommendation
          inventory │ scoring │ gaps │ redundancy
```

### Pass 2 — Data follow-up (only when specialist needs more data)
If APMAgent or AssessmentAgent need Applications CSV and it wasn't in the original query,
`run_workflow` returns `needs_user_input=True` with a prompt. Once the user supplies the data:

```
User's extra data (Applications CSV)
    │
    ▼
OrchestrationAgent        ← routes directly using CACHED entity_result + route
    │                        Entity Agent is NOT called again
    └─► APMAgent / AssessmentAgent
```

`entity_result` and `orchestration_result` from Pass 1 are passed into `run_workflow()` on Pass 2,
so entity extraction is skipped entirely.

## Key Files

| File | Role |
|------|------|
| `agents/base_agent.py` | Base class — Azure OpenAI client, Responses API, Pydantic structured output, `_strict_schema()` for OpenAI strict mode |
| `agents/entity_agent.py` | Extracts structured JSON context (`EntityResult` Pydantic model) |
| `agents/orchestration.py` | `process_query()` entry point; calls Entity Agent, then routes (`RouteResult`) |
| `agents/capability_agent.py` | Generates hierarchical business capability maps (CSV) |
| `agents/apm_agent.py` | Maps applications to capabilities (CSV) |
| `agents/assessment_agent.py` | Assesses portfolio using TIME framework; recommends Tolerate/Invest/Migrate/Eliminate |
| `main.py` | CLI runner; `run_workflow(user_input, entity_result, orchestration_result)` |
| `app.py` | Flask web UI; `POST /api/run` accepts optional cached context for Pass 2 |
| `config.py` | Reads `.env`; exposes `Config.AZURE_ENDPOINT`, `Config.MODEL_NAME`, etc. |
| `schemas/models.py` | `WorkflowResult` pydantic model — returned by every `run_workflow()` call |
| `utils/helpers.py` | `has_section`, `extract_section`, `clean_csv_output` |
| `templates/index.html` | Single-page web UI; caches entity/route context for Pass 2 |
| `evaluate.py` | SBERT evaluation script — scores pre-generated CSVs against GT |
| `plot_fig11.py` | Fig. 11 generation script — grouped bar charts with error bars |
| `queries/query1_insurance.txt` | Ready-to-paste Query 1 for insurance (59 apps) |
| `queries/query1_banking.txt` | Ready-to-paste Query 1 for banking (40 apps) |
| `queries/enrich_for_q2.py` | Merges S1 mapping output with GT scores for Query 2 input |
| `data/ground_truth_insurance_APQC.csv` | 59-app synthetic insurance dataset (expert-curated capability map + TIME labels) |
| `data/ground_truth_BIAN_banking.csv` | 40-app banking dataset (BIAN V9.1 service domain labels) |

## Environment Variables (`.env`)
```
AZURE_ENDPOINT=https://<resource>.openai.azure.com/openai/v1
OPENAI_API_KEY=<azure-api-key>
MODEL_NAME=gpt-5.4-1
FLASK_SECRET_KEY=...
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
```

## Running

```bash
pip install -r requirements.txt

# CLI
python main.py

# Web UI
python app.py   # → http://localhost:5000
```

## run_workflow() Signature

```python
run_workflow(
    user_input: str,
    entity_result: dict | None = None,        # None → run full Pass 1
    orchestration_result: dict | None = None, # None → run full Pass 1
) -> WorkflowResult
```

Pass 1: both optional args are `None` — full Orchestration → Entity → Orchestration → Specialist flow.
Pass 2: both are supplied — entity extraction skipped, Orchestration routes directly.

## API Pattern
`BaseAgent.run(user_message)` calls the OpenAI Responses API:
```python
client.responses.create(
    model=self.model,
    instructions=self.instructions,   # system prompt
    input=user_message,               # user turn
    text={"format": self.response_format}  # only when set (JSON agents)
)
```
Response text is read from `response.output_text`.

Structured output agents (Entity, Orchestration) use `output_type=<PydanticModel>`.
`_strict_schema()` in `base_agent.py` post-processes Pydantic's JSON schema to satisfy
OpenAI strict mode: adds `additionalProperties: false` and moves all properties into
`required` on every object node.

## Agents Overview

### EntityAgent
Extracts structured context from user input into `EntityResult`:
- `industry`, `region`, `levels`, `artefact` (capability_map | apm | assessment), `activity`

### OrchestrationAgent
Routes queries to the correct specialist via `RouteResult`:
- `CAPABILITY_ONLY` → CapabilityAgent
- `APM_ACTIVITY` → APMAgent (budgeting, rationalization, lifecycle, mapping)
- `ASSESSMENT_ACTIVITY` → AssessmentAgent (inventory, scoring, gaps, redundancy)

### AssessmentAgent — TIME Framework + Scoring Scales
Portfolio recommendations use Gartner's TIME framework:
- **Tolerate** — maintain in current state
- **Invest** — targeted for enhancement or expansion
- **Migrate** — planned for replacement
- **Eliminate** — scheduled for decommissioning

Input scoring scales (used in application inventory):
- Functional fit: Perfect > Appropriate > Insufficient
- Technical fit: Fully Appropriate > Adequate > Unreasonable
- Business criticality: Mission Critical > Business Critical > Business Operational > Administrative Service
- Lifecycle: Active | Planned | Retired | End of Life

## Evaluation — APMBench

Two-query workflow per dataset. **No app IDs** — matching is by application name.

### Datasets

| Key | Apps | Description |
|-----|------|-------------|
| `ins` | 59 | Synthetic insurance portfolio — expert-curated capability map and TIME labels |
| `bank` | 40 | Banking portfolio — ground truth aligned to BIAN Service Landscape V9.1 |

### Step 1 — Run Query 1 (Capability Map + Mapping)
Paste `queries/query1_insurance.txt` or `queries/query1_banking.txt` into the web UI.
Save the CSV output as `results/ins_mapping.csv` or `results/bank_mapping.csv`.

### Step 2 — Prepare Query 2 input
```bash
python queries/enrich_for_q2.py --s1 results/bank_mapping.csv --dataset bank
# writes queries/query2_bank_enriched.txt
```
Paste that file into the web UI. Save output as `results/bank_assessment.csv`.

### Step 3 — Evaluate with SBERT
```bash
# Single run
python evaluate.py --dataset bank --s1 results/bank_mapping.csv --s2 results/bank_assessment.csv
python evaluate.py --dataset ins  --s1 results/ins_mapping.csv  --s2 results/ins_assessment.csv

# 3 runs → mean ± stdev
python evaluate.py --dataset bank \
  --s1 results/bank_mapping_r1.csv results/bank_mapping_r2.csv results/bank_mapping_r3.csv \
  --s2 results/bank_assessment_r1.csv results/bank_assessment_r2.csv results/bank_assessment_r3.csv
```

Outputs in `results/`:
- `eval_s1_runs.csv` — per-app capability match scores (all runs)
- `eval_s2_runs.csv` — per-app TIME recommendation scores (all runs)
- `eval_confusion.csv` — per-class Precision/Recall/F1 (paper figure)
- `eval_summary.csv` — Task Completion, Accuracy, Macro F1, Mean Similarity (paper table)

### Metrics
| System | Metric | Description |
|--------|--------|-------------|
| S1 | Task Completion | % of apps mapped to ≥1 capability in valid CSV output |
| S1 | Semantic Match | % of mapped apps with SBERT cosine similarity ≥ 0.6 against GT |
| S1 | Mean Similarity | Average SBERT cosine score across all mapped apps |
| S2 | Task Completion | % of apps with both a redundancy flag AND actionable recommendation |
| S2 | Rec Accuracy | % of TIME labels matching GT exactly |
| S2 | Macro F1 | Unweighted mean F1 across Tolerate/Invest/Migrate/Eliminate (handles class imbalance) |

## Known Issues / Fixes Applied
- **400 Missing text.format.name**: Responses API requires `name` at the format level, not inside `json_schema`. Fixed in `base_agent.py`.
- **400 additionalProperties required**: OpenAI strict mode requires `additionalProperties: false` + all properties in `required`. Fixed via `_strict_schema()` in `base_agent.py`.
- **Assessment agent empty output**: Agent rules referenced `Low/Medium/High` but input uses `Perfect/Appropriate/Insufficient`. Fixed in `assessment_agent.py` with correct scoring scales and a hard rule to output a row for every app.
- **pycache stale code**: After editing agents, always run `Get-ChildItem -Recurse -Filter __pycache__ | Remove-Item -Recurse -Force` before restarting.

## Extending — Adding a New Agent
1. Subclass `BaseAgent` in `agents/`, pass `instructions=` and `model=Config.MODEL_NAME`
2. For structured JSON output, pass `output_type=YourPydanticModel`
3. Add the new route constant to `OrchestrationAgent.instructions`
4. Add the route branch in `main.py:run_workflow()`
