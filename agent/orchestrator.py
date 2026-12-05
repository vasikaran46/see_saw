import json

from agent.llm import chat_completion
from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DEFINITIONS, AVAILABLE_TOOLS

MAX_TOOL_ROUNDS = 5

def investigate_incident(incident: dict):
    """
    Run an AI investigation for a specific incident.

    The LLM can request approved investigation tools.
    Python executes the tools and returns their results.
    """

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": (
                "Investigate the following application incident.\n\n"
                + json.dumps(incident, default=str)
                + "\n\nCollect relevant evidence using your tools "
                  "before producing your investigation report."
            )
        }
    ]

    used_tools = []
    selected_model = None

    for round_number in range(MAX_TOOL_ROUNDS):

        assistant_message, selected_model = chat_completion(
            messages,
            tools=TOOL_DEFINITIONS
        )

        tool_calls = assistant_message.tool_calls

        if not tool_calls:
            content = assistant_message.content or ""

            try:
                report = json.loads(content)
            except json.JSONDecodeError:
                report = {
                    "summary": "AI investigation completed.",
                    "root_cause": content,
                    "confidence": None,
                    "severity": incident.get("severity", "unknown"),
                    "evidence": [],
                    "hypotheses": [],
                    "recommended_action": {
                        "action": "none",
                        "reason": "The response was not valid structured JSON.",
                        "risk": "low",
                        "requires_approval": True
                    },
                    "limitations": ["Could not parse structured report."]
                }

            report["model_used"] = selected_model
            report["tools_used"] = used_tools

            return report

        messages.append({
            "role": "assistant",
            "content": assistant_message.content,
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments
                    }
                }
                for call in tool_calls
            ]
        })

        for call in tool_calls:

            tool_name = call.function.name

            if tool_name not in AVAILABLE_TOOLS:
                result = {"error": "Tool is not permitted"}
            else:
                try:
                    arguments = json.loads(
                        call.function.arguments or "{}"
                    )

                    result = AVAILABLE_TOOLS[tool_name](
                        **arguments
                    )

                    used_tools.append(tool_name)

                except Exception as error:
                    result = {"error": str(error)}

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, default=str)
            })

    raise RuntimeError(
        "Agent reached its maximum investigation tool-call rounds."
    )