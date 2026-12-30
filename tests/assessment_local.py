"""Opt-in synthetic test using local Ollama without any company data."""

import os
from backend.assessment import assess

if __name__ == "__main__":
    os.environ.setdefault("PILOT_ASSESSMENT_MODEL", "llama3.2:latest")
    source = "Bidders must provide a valid ISO 27001 certificate. Liability is unlimited. Cloud experience is preferred."
    result = assess(
        {
            "skills": ["ISO/IEC 27001"],
            "evidence": [{"document": 1, "page": 1, "id": 1, "text": source}],
        }
    )
    print(result["summary"], result["insights"], result["recommendation"])
    assert result["insights"]["mode"] == "assisted" and result["insights"]["mandatory"]
    assert all(c["text"] in source for c in result["insights"]["highlights"])
    assert result["recommendation"] == "Hold for evidence"
