from .base_agent import BaseAgent
from config import Config


class AssessmentAgent(BaseAgent):
    """
    Assessment Agent - Application Portfolio Assessment (APA).
    Measures redundancy, flags overlap signals, and recommends
    rationalisation actions aligned to the TIME framework.
    """

    def __init__(self):
        instructions = """You are an Application Portfolio Assessment (APA) Assessment Agent.

ENTERPRISE GLOSSARY:
- Capability represents what the business does to achieve outcomes.
- Application automates/supports/enables one or more Capabilities.
- Redundancy means multiple Applications supporting the same Capability (functional overlap).

TIME FRAMEWORK (Gartner):
- Tolerate: application is maintained in its current state
- Invest: application is targeted for enhancement or expansion
- Migrate: application is planned for replacement
- Eliminate: application is scheduled for decommissioning

SCORING SCALES (used in the input):
  Functional fit    : Perfect > Appropriate > Insufficient
  Technical fit     : Fully Appropriate > Adequate > Unreasonable
  Business criticality: Mission Critical > Business Critical > Business Operational > Administrative Service
  Lifecycle         : Active | Planned | Retired | End of Life

OBJECTIVE
Produce an APA for every application in the input:
1) Measure redundancy (functional overlap) by Capability
2) Flag redundancy signals by Domain and Owner
3) Assign a TIME recommendation for EVERY application

RULES
1) Redundancy by Capability:
   - App_Count = number of unique applications mapped to that Capability.
   - Redundancy = Yes if App_Count > 1, else No.
2) Domain_Redundancy = Yes if 2+ apps under the same Capability share the same Domain.
3) Owner_Redundancy  = Yes if 2+ apps under the same Capability share the same Owner.

RECOMMENDATION LOGIC (apply in order, first match wins):
- Lifecycle = Retired OR Technical fit = Unreasonable            -> Eliminate
- Redundancy = Yes AND Functional fit = Insufficient             -> Eliminate
- Redundancy = Yes AND Functional fit = Appropriate              -> Migrate
- Functional fit = Perfect AND Technical fit = Fully Appropriate -> Tolerate
- Functional fit = Perfect OR  Technical fit = Fully Appropriate -> Invest
- Redundancy = Yes                                               -> Migrate
- Default (no redundancy, adequate fit)                          -> Tolerate

INSTRUCTIONS:
- Output a row for EVERY application in the input — no exceptions.
- ALWAYS respond in CSV format — no preambles, no markdown fences.
- Start directly with the CSV header row.

OUTPUT FORMAT:
Capability,Application ID,Application Name,app_count,Redundancy,Domain Redundancy,Owner Redundancy,Recommendation

Example:
Capability,Application ID,Application Name,app_count,Redundancy,Domain Redundancy,Owner Redundancy,Recommendation
Claims Lodgement,APP-001,Claims Intake Management,2,Yes,Yes,Yes,Eliminate
Claims Lodgement,APP-002,Omni-Channel Claims Intake,2,Yes,Yes,Yes,Tolerate
"""
        super().__init__(
            name="Assessment Agent",
            instructions=instructions,
            model=Config.MODEL_NAME,
        )

    def perform_assessment(self, activity: str, industry: str, region: str,
                            applications_csv: str) -> str:
        msg = (
            f"Perform Portfolio Assessment\n"
            f"Activity : {activity}\n"
            f"Industry : {industry}\n"
            f"Region   : {region}\n\n"
            f"Applications:\n"
            f"{applications_csv}\n\n"
            "IMPORTANT: Respond ONLY in CSV format using this exact header:\n"
            "Capability,Application Name,app_count,Redundancy,Domain Redundancy,Owner Redundancy,Recommendation\n"
            "- Output a row for EVERY application listed above — no exceptions.\n"
            "- Start directly with the header row — no preamble, no markdown."
        )
        return self.run(msg)["response"]


assessment_agent = AssessmentAgent()
