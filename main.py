#!/usr/bin/env python3
"""
Application Portfolio Management — CLI
======================================
FLOW:
  User Query
    │
    ▼
  Orchestration Agent  ← receives EVERY query first
    │
    ▼
  Entity Agent         ← called for context extraction
    │  (returns context)
    ▼
  Orchestration Agent  ← makes routing decision
    │
    ├──► Capability Agent   (CAPABILITY_ONLY)
    ├──► APM Agent          (APM_ACTIVITY)
    │      budgeting │ rationalization │ lifecycle │ mapping
    └──► Assessment Agent   (ASSESSMENT_ACTIVITY)
           inventory │ scoring │ gaps │ redundancy

  If a specialist agent needs extra data (e.g. Applications CSV),
  Orchestration asks the user and routes directly — NO second entity extraction.
"""

import sys
from typing import Optional
from agents import (
    orchestration_agent,
    capability_agent, apm_agent, assessment_agent,
)
from schemas import WorkflowResult
from utils   import has_section, extract_section, clean_csv_output


# ── Core workflow ────────────────────────────────────────────────────────────

def run_workflow(
    user_input: str,
    entity_result: Optional[dict] = None,
    orchestration_result: Optional[dict] = None,
) -> WorkflowResult:
    """
    Run the APM workflow.

    First call  — entity_result / orchestration_result are None:
      Orchestration Agent → Entity Agent → Orchestration routes → Specialist

    Second call — entity_result / orchestration_result are supplied:
      Orchestration routes directly to Specialist using cached context.
      Entity Agent is NOT called again.
    """

    # ── Steps 1–3: Orchestration is always the entry point ──────────────────
    if entity_result is None:
        print("[1/4] Orchestration Agent — receiving user query …")
        print("[2/4] Orchestration → Entity Agent — extracting context …")
        entity_result, orchestration_result = orchestration_agent.process_query(user_input)

        print("      ✓ Context extracted")
        print(f"        industry : {entity_result.get('industry')}")
        print(f"        region   : {entity_result.get('region')}")
        print(f"        artefact : {entity_result.get('artefact')}")
        print(f"        activity : {entity_result.get('activity', 'N/A')}")
        print(f"        levels   : {entity_result.get('levels', 3.0)}")

        print("\n[3/4] Entity Agent → Orchestration — context returned, determining route …")
        route = orchestration_result["route"]
        print(f"      ✓ Route  : {route}")
        print(f"        Reason : {orchestration_result.get('reasoning', '')}")
    else:
        # Second pass — skip entity extraction, use cached context
        route = orchestration_result["route"]
        print("[1/4] Orchestration Agent — using cached context (no re-extraction) …")
        print(f"      ✓ Route  : {route} (cached)")

    # ── Step 4: Orchestration routes to specialist ───────────────────────────
    capability_result = apm_result = assessment_result = None

    # 4a ── Capability generation ─────────────────────────────────────────────
    if route == "CAPABILITY_ONLY":
        print("\n[4/4] Orchestration → Capability Agent — generating capability map …")
        capability_result = clean_csv_output(
            capability_agent.generate_capabilities(
                industry  = entity_result["industry"],
                region    = entity_result["region"],
                num_levels= float(entity_result.get("levels", 3)),
            )
        )
        print("      ✓ Capability map generated")

    # 4b ── APM activities ─────────────────────────────────────────────────────
    elif route == "APM_ACTIVITY":
        if not has_section(user_input, "Applications"):
            return WorkflowResult(
                route=route,
                entity_result=entity_result,
                orchestration_result=orchestration_result,
                needs_user_input=True,
                prompt=(
                    "Please provide your applications data.\n"
                    "Paste it under an 'Applications:' header using the columns:\n"
                    "app_id, Application Label, description, domain, lifecycle, owner,\n"
                    "Business criticality, Functional fit, Technical fit, cost, Application Type"
                ),
            )

        print(f"\n[4/4] Orchestration → APM Agent — performing {entity_result.get('activity','apm')} …")
        apps_csv = extract_section(user_input, "Applications")
        activity = entity_result.get("activity", "general")
        caps_csv = None

        if activity == "mapping":
            if has_section(user_input, "Capabilities"):
                caps_csv = extract_section(user_input, "Capabilities")
            else:
                print("      → No capabilities provided – generating them first …")
                caps_csv = clean_csv_output(
                    capability_agent.generate_capabilities(
                        industry  = entity_result["industry"],
                        region    = entity_result["region"],
                        num_levels= float(entity_result.get("levels", 3)),
                    )
                )

        apm_result = clean_csv_output(
            apm_agent.perform_apm_analysis(
                activity         = activity,
                industry         = entity_result["industry"],
                region           = entity_result["region"],
                applications_csv = apps_csv,
                capabilities_csv = caps_csv,
            )
        )
        print(f"      ✓ APM {activity} complete")

    # 4c ── Assessment activities ──────────────────────────────────────────────
    elif route == "ASSESSMENT_ACTIVITY":
        if not has_section(user_input, "Applications"):
            return WorkflowResult(
                route=route,
                entity_result=entity_result,
                orchestration_result=orchestration_result,
                needs_user_input=True,
                prompt=(
                    "Please provide your applications data.\n"
                    "Paste it under an 'Applications:' header. "
                    "Include the human-provided score columns:\n"
                    "Business criticality, Functional fit, Technical fit"
                ),
            )

        print(f"\n[4/4] Orchestration → Assessment Agent — performing {entity_result.get('activity','assessment')} …")
        apps_csv = extract_section(user_input, "Applications")
        activity = entity_result.get("activity", "general")

        assessment_result = clean_csv_output(
            assessment_agent.perform_assessment(
                activity         = activity,
                industry         = entity_result["industry"],
                region           = entity_result["region"],
                applications_csv = apps_csv,
            )
        )
        print(f"      ✓ Assessment {activity} complete")

    return WorkflowResult(
        route                = route,
        entity_result        = entity_result,
        orchestration_result = orchestration_result,
        capability_result    = capability_result,
        apm_result           = apm_result,
        assessment_result    = assessment_result,
    )


# ── I/O helpers ──────────────────────────────────────────────────────────────

def read_multiline_input(prompt: str) -> str:
    print(prompt)
    print("(Press Enter twice to submit)\n")
    lines = []
    while True:
        try:
            line = input()
            if line.strip() == "":
                break
            lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)


def print_results(result: WorkflowResult):
    SEP = "=" * 70
    print(f"\n{SEP}\nRESULTS  |  Route: {result.route}\n{SEP}\n")

    if result.capability_result:
        print("─── CAPABILITY MAP ───────────────────────────────────────────────")
        print(result.capability_result)

    if result.apm_result:
        act = result.entity_result.get("activity", "").upper()
        print(f"─── APM — {act} ──────────────────────────────────────────────────")
        print(result.apm_result)

    if result.assessment_result:
        act = result.entity_result.get("activity", "").upper()
        print(f"─── ASSESSMENT — {act} ──────────────────────────────────────────")
        print(result.assessment_result)

    print(f"\n{SEP}\nDONE\n{SEP}")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    SEP = "=" * 70
    print(f"{SEP}\nAPPLICATION PORTFOLIO MANAGEMENT\n{SEP}\n")
    print("FLOW: User → Orchestration → Entity → Orchestration → Agent\n")

    user_input = read_multiline_input(
        "Paste your request below.\n"
        "Tip: include Industry, Region, and (for APM/Assessment) an 'Applications:' section."
    )

    if not user_input.strip():
        print("No input provided. Exiting.")
        sys.exit(0)

    print(f"\n{SEP}\nPROCESSING\n{SEP}\n")

    try:
        result = run_workflow(user_input)

        if result.needs_user_input:
            print(f"\n{SEP}\nADDITIONAL INPUT NEEDED\n{SEP}\n")
            extra = read_multiline_input(result.prompt)
            # Pass cached entity + route — Orchestration routes directly, no re-extraction
            result = run_workflow(
                extra,
                entity_result        = result.entity_result,
                orchestration_result = result.orchestration_result,
            )

        print_results(result)

    except Exception as e:
        print(f"\n❌  Workflow error: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
