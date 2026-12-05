from agent.llm import chat_completion, list_available_models

print("Checking available models...")

models = list_available_models()
print(models)

print("\nTesting primary model...")

message, model = chat_completion([
    {
        "role": "system",
        "content": "You are a concise technical assistant."
    },
    {
        "role": "user",
        "content": "Explain CPU monitoring in one sentence."
    }
])

print("Model:", model)
print("Response:", message.content)
