from pydantic import BaseModel, Field
from .base_agent import BaseAgent
from .entity_agent import entity_agent
from config import Config


class RouteResult(BaseModel):
    """Structured output schema for the Orchestration Agent."""
    route:     str = Field(description="CAPABILITY_ONLY | APM_ACTIVITY | ASSESSMENT_ACTIVITY")
    reasoning: str = Field(description="Brief explanation of the routing decision")


class OrchestrationAgent(BaseAgent):
    """
    Central control hub -- receives EVERY query first.
    Delegates to Entity Agent for context, then routes to the correct specialist.
    Uses structured output (RouteResult) via the OpenAI Agents SDK.
    """

    def __init__(self):
        instructions = (
            "You are the Orchestration Agent, the central control hub of an "
            "Application Portfolio Management system.\n"
            "\n"
            "You receive the original user query AND the structured context extracted by the Entity Agent.\n"
            "Your job is to decide which specialised agent should handle the request.\n"
            "\n"
            "ROUTING OPTIONS:\n"
            "\n"
            "1. CAPABILITY_ONLY\n"
            "   When: artefact = capability_map OR user wants a capability map with no APM/assessment work\n"
            "   Indicators: generate capabilities, capability map, no applications mentioned\n"
            "\n"
            "2. APM_ACTIVITY\n"
            "   When: artefact = apm\n"
            "   Covers ALL four APM activities:\n"
            "     budgeting       -> analyse costs, recommend budgets\n"
            "     rationalization -> keep / retire / replace / consolidate\n"
            "     lifecycle       -> plan retirement roadmaps, migration\n"
            "     mapping         -> assign applications to capabilities\n"
            "\n"
            "3. ASSESSMENT_ACTIVITY\n"
            "   When: artefact = assessment\n"
            "   Covers ALL four assessment activities:\n"
            "     inventory -> catalogue applications\n"
            "     scoring   -> present and analyse existing human-provided scores\n"
            "     gaps      -> flag poor score combinations for human review\n"
            "     redundancy -> identify overlapping applications\n"
            "\n"
            "IMPORTANT:\n"
            "- Application-to-capability MAPPING is handled by APM Agent (not Assessment Agent)\n"
            "- Assessment Agent NEVER scores applications; scores come from humans\n"
            "- Default to CAPABILITY_ONLY when unclear and no applications are mentioned\n"
        )
        super().__init__(
            name="Orchestration Agent",
            instructions=instructions,
            model=Config.MODEL_NAME,
            output_type=RouteResult,
        )

    def process_query(self, user_input: str) -> tuple:
        entity_result        = entity_agent.extract_entities(user_input)
        orchestration_result = self.route_request(user_input, entity_result)
        return entity_result, orchestration_result

    def route_request(self, user_input: str, entity_data: dict) -> dict:
        msg = (
            f"User query:\n{user_input}\n\n"
            f"Extracted context:\n{entity_data}\n\n"
            "Determine the route."
        )
        result = self.run(msg)
        return self.parse_json_response(result["response"])


orchestration_agent = OrchestrationAgent()
