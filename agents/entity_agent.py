from typing import Optional
from pydantic import BaseModel, Field
from .base_agent import BaseAgent
from config import Config


class EntityResult(BaseModel):
    """Structured output schema for the Entity Agent."""
    industry: str           = Field(description="Business sector")
    region:   str           = Field(description="Geography")
    levels:   float         = Field(default=3.0, description="Number of L1 capabilities")
    artefact: str           = Field(description="capability_map | apm | assessment")
    activity: Optional[str] = Field(default=None, description="Specific sub-task")


class EntityAgent(BaseAgent):
    """
    Context-extraction agent.
    Called BY the Orchestration agent -- not invoked directly by the workflow.
    Uses structured output (EntityResult) via the OpenAI Agents SDK.
    """

    def __init__(self):
        instructions = (
            "You are an Entity Extraction Agent for an Application Portfolio Management system.\n"
            "\n"
            "Your role is to extract structured information from user input.\n"
            "\n"
            "EXTRACT THESE FIELDS:\n"
            "1. industry  = Business sector (e.g. Insurance, Banking, Healthcare, Retail)\n"
            "2. region    = Geography (e.g. Australia, North America, Europe)\n"
            "3. levels    = Number of Level 1 capabilities requested (number, default 3.0)\n"
            "4. artefact  = One of: capability_map | apm | assessment\n"
            "5. activity  = Specific task (see below)\n"
            "\n"
            "ARTEFACT + ACTIVITY mapping:\n"
            "  capability_map -> activity: generation (or null)\n"
            "  apm            -> activity: budgeting | rationalization | lifecycle | mapping\n"
            "  assessment     -> activity: inventory | scoring | gaps | redundancy\n"
            "\n"
            "INFERENCE RULES:\n"
            "  capability, capability map                      -> capability_map\n"
            "  budget, rationali, lifecycle, map to capab      -> apm\n"
            "  assess, score, gap, redundan, inventor          -> assessment\n"
            "\n"
            "Example:\n"
            "Input: Generate a capability map for Insurance in Australia with 6 levels\n"
            "Output: industry=Insurance, region=Australia, levels=6.0, artefact=capability_map, activity=generation\n"
        )
        super().__init__(
            name="Entity Agent",
            instructions=instructions,
            model=Config.MODEL_NAME,
            output_type=EntityResult,
        )

    def extract_entities(self, user_input: str) -> dict:
        result = self.run(user_input)
        return self.parse_json_response(result["response"])


entity_agent = EntityAgent()
