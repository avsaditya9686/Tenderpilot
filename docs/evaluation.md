# Development evaluation

Run `python -m evals.run` from the repository root with .workspace activated. The fixture has eight short passages, eight exact keyword queries, an absent query and five labelled mandatory clauses.

The first rule set missed “Candidates need a security certificate” and classified “No training is required” as mandatory. Recall and precision were both 4/5. After adding a need pattern and negative wording checks, both were 5/5 on the same development examples. Top-one keyword page hits were 8/8 and the absent query returned no match. These numbers measure a regression fixture used to tune the rules.

The sequential and parallel implementations apply the same rules. In one 30-iteration local run their median durations were 0.071 ms and 1.239 ms respectively. Orchestration adds cost for tiny CPU tasks. It provides independent branches and explicit recommendation routing. This comparison cannot establish benefits over a single LLM agent.

The browser smoke test retrieves a German ISO clause on page two, adds a synthetic company reference and records a reviewer decision. It does not estimate semantic recall. Further evaluation needs held-out bilingual tenders, independently labelled evidence and missing answers, retrieval recall at five, unsupported claim and citation rates, workflow completion and full-request latency under load. The parser can split compound clauses, miss negation and repeat overlapping text. Review every assessment against the original PDF.
