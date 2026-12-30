# Development evaluation

Run `python -m evals.run` from the repository root with .workspace activated. The fixture has eight short passages, eight exact keyword queries, an absent query and five labelled mandatory clauses.

The first rule set missed “Candidates need a security certificate” and classified “No training is required” as mandatory. Recall and precision were both 4/5. After adding a need pattern and negative wording checks, both were 5/5 on the same development examples. Top-one keyword page hits were 8/8 and the absent query returned no match. These numbers measure a regression fixture used to tune the rules.

The sequential and parallel implementations apply the same rules. In one 30-iteration local run their median durations were 0.071 ms and 1.239 ms respectively. Orchestration adds cost for tiny CPU tasks. It provides independent branches and explicit recommendation routing. This comparison cannot establish benefits over a single LLM agent.

The browser smoke test retrieves a German ISO clause on page two, adds a synthetic company reference and records a reviewer decision. It does not estimate semantic recall. Further evaluation needs held-out bilingual tenders, independently labelled evidence and missing answers, retrieval recall at five, unsupported claim and citation rates, workflow completion and full-request latency under load. The parser can split compound clauses, miss negation and repeat overlapping text. Review every assessment against the original PDF.

## Local batch coverage · 30 December 2026

Run `PILOT_ASSESSMENT_MODEL=llama3.2:latest .workspace/bin/python -m evals.coverage` with Ollama running. The synthetic fixture contains 26 lines across two documents. The first run under concurrent scanner load covered 24 lines and the desk reported partial coverage. A standalone run covered 26/26. The model selected one of two labelled mandatory requirements, missing the English certificate clause on page 24. The combined rules and model recovered both with zero false positives. Both evaluated citations matched their document, page and text. Exact matches do not establish that the interpretation is correct.

For a local annotated benchmark, append the path to an authorised JSON array. Give each row integer document and page identifiers, a single clause as text and a boolean mandatory label. Keep private data outside Git. The scorer reports zero-based row positions, coverage, selection errors and exact citation matches. Real-world accuracy and unsupported interpretations still need independent review.

## Bilingual retrieval and recovery · 30 December 2026

Run `.workspace/bin/python -m evals.retrieval` with local Qdrant and cached multilingual MiniLM. The fixture pairs eight short pages with eight answerable queries, mostly across languages, and two unrelated queries. To test permitted text locally, append a JSON file path with keys `pages` (a list of strings) and `queries` (pairs of query and expected one-based page number, or null when absent). The script creates and removes an isolated collection.

| Method | Top 1 | Top 5 | Correct empty results | Median | First query |
|---|---|---|---|---|---|
| Keyword | 1/8 | 1/8 | 2/2 | 0.14 ms | 1.82 ms |
| Hybrid | 7/8 | 7/8 | 1/2 | 142.91 ms | 7588.21 ms |

Hybrid search missed one page and returned an unrelated passage once. Retrieval alone cannot establish answer support. The first hybrid call includes local model loading and indexing. Use held-out annotated tenders before adjusting similarity thresholds.

Run `ops/recovery-test.sh` with the private Docker services running. It creates a disposable PostgreSQL database and Qdrant collection. The drill interrupted a process while it held a row lock after the first committed checkpoint. Four concurrent consumers and a final queue drain recovered 32/32 verified reports in 0.31 seconds of queue processing. This measures tiny rules-only snapshots. The drill also removed and rebuilt a one-point test collection from the saved embedding. Production throughput, offsite restoration and model inference under load remain unmeasured.
