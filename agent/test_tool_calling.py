
from agent.llm import chat_completion
from agent.tools import TOOL_DEFINITIONS

messages = [
    {
        "role": "system",
        "content": (
            "You are a monitoring assistant. "
            "When asked about application metrics, "
            "you MUST call get_recent_metrics."
        )
    },
    {
        "role": "user",
        "content": "Retrieve the latest 5 application metrics."
    }
]

message, model = chat_completion(
    messages,
    tools=TOOL_DEFINITIONS
)

print("Model:", model)
print("Response:", message)

if message.tool_calls:
    for call in message.tool_calls:
        print("Requested tool:", call.function.name)
        print("Arguments:", call.function.arguments)
else:
    print("No tool call received.")
