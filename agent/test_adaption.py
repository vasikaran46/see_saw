import types

import pytest

import agent.llm as llm


def test_llm_missing_api_key_raises_runtime_error(monkeypatch):
    monkeypatch.delenv("ADAPTION_API_KEY", raising=False)
    monkeypatch.setattr(llm, "_client", None)

    with pytest.raises(RuntimeError, match="ADAPTION_API_KEY is missing"):
        llm.chat_completion([{"role": "user", "content": "hello"}])


def test_llm_falls_back_when_primary_model_fails(monkeypatch):
    calls = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            calls.append(kwargs["model"])
            if kwargs["model"] == "primary-model":
                raise RuntimeError("primary failed")
            return types.SimpleNamespace(
                choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="ok"))]
            )

    fake_client = types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=FakeCompletions())
    )
    monkeypatch.setenv("ADAPTION_API_KEY", "test-key")
    monkeypatch.setenv("LLM_PRIMARY_MODEL", "primary-model")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(llm, "_client", fake_client)

    message, model = llm.chat_completion([{"role": "user", "content": "hello"}])

    assert calls == ["primary-model", "fallback-model"]
    assert model == "fallback-model"
    assert message.content == "ok"


if __name__ == "__main__":
    print("Checking available models...")
    print(llm.list_available_models())

    print("\nTesting primary model...")
    message, model = llm.chat_completion([
        {"role": "system", "content": "You are a concise technical assistant."},
        {"role": "user", "content": "Explain CPU monitoring in one sentence."},
    ])
    print("Model:", model)
    print("Response:", message.content)
