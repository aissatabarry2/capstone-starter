from fastapi.testclient import TestClient

import app.main as main_module

client = TestClient(main_module.app)


def test_ask_returns_latency_and_tokens(monkeypatch):
    def fake_ollama(prompt):
        return {
            "response": "salut",
            "eval_count": 5,
            "prompt_eval_count": 3,
            "eval_duration": 1_000_000_000,
        }

    monkeypatch.setattr(main_module, "call_ollama", fake_ollama)
    response = client.post("/ask", params={"prompt": "bonjour"})
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "salut"
    assert data["tokens_in"] == 3
    assert data["tokens_out"] == 5
    assert data["tokens_per_s"] == 5.0
    assert "latency_s" in data


def test_ask_returns_503_when_llm_is_down(monkeypatch):
    def broken(prompt):
        raise OSError("connexion refusée")

    monkeypatch.setattr(main_module, "call_ollama", broken)
    response = client.post("/ask", params={"prompt": "bonjour"})
    assert response.status_code == 503


def test_ask_rejects_empty_prompt():
    response = client.post("/ask", params={"prompt": ""})
    assert response.status_code == 422