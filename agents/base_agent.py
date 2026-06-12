import json, copy
from typing import Optional, Dict, Any, Type
from openai import OpenAI
from config import Config


def _strict_schema(schema: dict) -> dict:
    """
    Make a Pydantic JSON schema compatible with OpenAI strict mode:
      1. additionalProperties: false on every object node
      2. Every property key listed in required (optional fields use anyOf[type, null])
    """
    schema = copy.deepcopy(schema)

    def _walk(node):
        if not isinstance(node, dict):
            return
        # Handle object nodes
        if node.get("type") == "object" or "properties" in node:
            node["additionalProperties"] = False
            # All properties must be in required for strict mode
            if "properties" in node:
                all_props = list(node["properties"].keys())
                node["required"] = all_props
        # Recurse into all values
        for v in list(node.values()):
            if isinstance(v, dict):
                _walk(v)
            elif isinstance(v, list):
                for item in v:
                    _walk(item)

    _walk(schema)
    return schema


class BaseAgent:
    """
    Base class using the OpenAI Responses API against Azure OpenAI endpoint.

    Supports structured JSON output via Pydantic models (output_type).
    When output_type is set the response_format is automatically derived from
    the model's JSON schema, equivalent to what the OpenAI Agents SDK does
    internally -- giving us Agents SDK semantics without the naming conflict.
    """

    def __init__(self, name: str, instructions: str,
                 model: str = None, tools: list = None,
                 response_format: Optional[dict] = None,
                 output_type: Optional[Type] = None):
        self.client = OpenAI(
            base_url=Config.AZURE_ENDPOINT,
            api_key=Config.OPENAI_API_KEY,
        )
        self.name            = name
        self.instructions    = instructions
        self.model           = model or Config.MODEL_NAME
        self.tools           = tools or []
        self._output_type    = output_type

        # Derive response_format from Pydantic output_type if provided.
        # Responses API expects name/schema at the format level (not nested in json_schema).
        # Strict mode also requires additionalProperties:false and all props in required.
        if output_type is not None:
            self.response_format = {
                "type":   "json_schema",
                "name":   output_type.__name__,
                "strict": True,
                "schema": _strict_schema(output_type.model_json_schema()),
            }
        else:
            self.response_format = response_format

    def run(self, user_message: str,
            thread_id: Optional[str] = None) -> Dict[str, Any]:
        """Call the Responses API. Returns {"response": str}."""
        kwargs: Dict[str, Any] = dict(
            model=self.model,
            instructions=self.instructions,
            input=user_message,
        )
        if self.response_format:
            kwargs["text"] = {"format": self.response_format}

        response = self.client.responses.create(**kwargs)
        return {"response": response.output_text}

    def parse_json_response(self, response: str) -> dict:
        text = response.strip()
        for fence in ("```json", "```"):
            if text.startswith(fence):
                text = text[len(fence):]
        if text.endswith("```"):
            text = text[:-3]
        return json.loads(text.strip())
