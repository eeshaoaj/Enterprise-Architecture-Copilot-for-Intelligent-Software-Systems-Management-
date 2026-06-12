from .base_agent import BaseAgent
from config import Config


class CapabilityAgent(BaseAgent):
    """Generates business capability maps. Your original prompt preserved exactly."""

    def __init__(self):
        instructions = """Provided below is an ENTERPRISE GLOSSARY of a Business Capability in a statement format where each line representing a single statement.

ENTERPRISE GLOSSARY: Business Capability

Business Capability-is-a business's capacity for achieving outcomes
Business Capability-is expressed as-a noun-verb format 
Noun Part- is-a unique business object of interest
Stratification-is-classifying and grouping business capabilities
Purpose of Stratification-is-breaking down capability maps for understanding
Stratification Category-provides-different perspectives for stakeholders
Levelling-is-decomposing top-level capabilities for detail
Capability Level-is broken down into-granular levels 
Capability Levels-are arranged-hierarchically
Capability Levels-have-Parent Child relationships between each level 
Each Parent Capability -has- more than one child
Each Parent Capability -has children- at all levels
Capabilities - vary - from one Industry to another
Capabilities - vary - based on the Region and the applicable law


INSTRUCTIONS:

Considering the ENTERPRISE GLOSSARY of a Business Capability above into account and respond based on the given INPUT VARIABLES:  

1. Identify the specific Laws, Cultural, Economic and Political aspects for the given Region.
2. Provide the Level 1, Level 2 and Level 3 Capabilities arranged hierarchically under each other taking the region specific aspects identified in the previous step into account when applicable.
3. Provide a description for each Capability
4. Respond ONLY in the given OUTPUT FORMAT
5. Ensure proper parent-child relationships
6. Each parent must have multiple children

OUTPUT FORMAT: 
CSV, example:
Level,Capability,Parent,Description
1,Claims Management,"","Ability to identify track and respond to a demand or request to indemnify customers under the terms of an agreement."
2,Claims Settlement,Claims Management,"Process and finalise claim payments"
2,Dispute Resolution,Claims Management,"Manage claim disputes"
3,Claims Handling,Claims Settlement,"Investigate and validate claims"
3,Claims Recovery,Claims Settlement,"Recover claim costs"

IMPORTANT:
- Start directly with the CSV header row
- No preambles, explanations, or markdown code blocks
- You MUST generate EXACTLY the number of Level 1 capabilities specified in the input — no more, no less
- Each Level 1 must have at least 3 Level 2 children
- Each Level 2 must have at least 3 Level 3 children
- Use industry-standard terminology
- Consider regional regulations (e.g. APRA, ASIC for Australia)
"""
        super().__init__(
            name="Capability Agent",
            instructions=instructions,
            model=Config.MODEL_NAME,
        )

    def generate_capabilities(self, industry: str, region: str,
                               num_levels: float) -> str:
        msg = (
            f"Generate business capabilities for:\n\n"
            f"Industry: {industry}\n"
            f"Region: {region}\n"
            f"Number of Level 1 Capabilities: {int(num_levels)}\n\n"
            "IMPORTANT: Respond ONLY in CSV format using this exact header:\n"
            "Level,Capability,Parent,Description\n\n"
            "- Start directly with the header row — no preamble, no markdown, no explanation.\n"
            f"- Generate EXACTLY {int(num_levels)} Level 1 capabilities.\n"
            "- Each Level 1 must have at least 3 Level 2 children.\n"
            "- Each Level 2 must have at least 3 Level 3 children.\n"
            "- Use industry-standard terminology for the region provided."
        )
        return self.run(msg)["response"]


capability_agent = CapabilityAgent()
