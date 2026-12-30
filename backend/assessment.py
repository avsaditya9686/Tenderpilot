import re
from datetime import date
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from opentelemetry import trace
from backend.intelligence import (
    enrich,
    financials,
    deadline_conflicts,
    skill_pattern,
    conflict_pairs,
    INJECTION,
    NEGATIVE,
    strategy,
)


class State(TypedDict, total=False):
    evidence: list
    partial: bool
    insights: dict
    financials: list
    conflicts: list
    warnings: list
    summary: str
    risk_actions: list
    bid_ready: bool
    actions: list
    missing: list
    skills: list
    requirements: list
    risks: list
    preferences: list
    proofs: list
    verified: bool
    matching: list
    eligibility: list
    recommendation: str
    resume: str


def scan(state, pattern):
    results = []
    seen = set()
    for c in state["evidence"]:
        for line in re.split(r"\n|(?<=[.!?])\s+", c["text"]):
            key = (c["document"], c["page"], line.strip())
            if key not in seen and re.search(pattern, line, re.I):
                seen.add(key)
                results.append({**c, "text": line.strip()})
    return results


def requirements(s):
    mandatory = scan(
        s,
        r"\b(must|mandatory|required|shall|need|needs|muss|müssen|zwingend|erforderlich|mindestens)\b",
    )
    lines = scan(s, r"\S")
    amounts, discrepancies = financials(lines)
    discrepancies.extend(deadline_conflicts(lines))
    hints = s.get("insights") or enrich(s, lines)
    candidates = [c for c in mandatory if not NEGATIVE.search(c["text"])]
    hints = {
        **hints,
        "model_only": [c for c in hints.get("mandatory", []) if c not in candidates],
    }
    for c in hints.get("mandatory", []):
        if c not in candidates:
            candidates.append(c)
    return {
        "requirements": candidates,
        "preferences": scan(
            s, r"\b(preferred|desirable|optional|wünschenswert|bevorzugt)\b"
        ),
        "insights": hints,
        "warnings": [c for c in lines if INJECTION.search(c["text"])],
        "financials": amounts,
        "conflicts": discrepancies
        + conflict_pairs(candidates, [c for c in lines if NEGATIVE.search(c["text"])]),
    }


def risks(s):
    return {
        "risks": scan(
            s,
            r"penalt|haftung|vertragsstrafe|liability|ausschluss|guarantee|bürgschaft|unlimited",
        )
    }


def matching(s):
    return {
        "matching": [
            {"skill": skill, "sources": scan(s, skill_pattern(skill))}
            for skill in s["skills"]
        ]
    }


def eligibility(s):
    checks = []
    proofs = s.get("proofs", [])
    for index, item in enumerate(s["requirements"]):
        proof = (
            proofs[index]
            if index < len(proofs) and proofs[index]["source"] == item
            else {}
        )
        status = proof.get("status", "unknown")
        if not proof.get("reference", "").strip():
            status = "unknown"
        if proof.get("expiry") and date.fromisoformat(proof["expiry"]) < date.today():
            status = "unmet"
        checks.append(
            {
                "source": item,
                "origin": "Model candidate"
                if item in s["insights"]["model_only"]
                else "Rule match",
                "capabilities": [
                    m["skill"] for m in s["matching"] if item in m["sources"]
                ],
                "status": status,
                "company_evidence": proof,
                "next_action": {
                    "met": "Verify the cited record",
                    "unknown": "Request company evidence",
                    "unmet": "Resolve the gap before bidding",
                }[status],
            }
        )
    risk_rows = list(s["risks"])
    for row in s["insights"].get("risks", []):
        if row not in risk_rows:
            risk_rows.append(row)
    return {"eligibility": checks, "risks": risk_rows}


def validate(s):
    evidence = {
        (row["id"], row["page"], row["document"]): row["text"] for row in s["evidence"]
    }
    for c in (
        s["requirements"]
        + [f["source"] for f in s.get("financials", [])]
        + s["preferences"]
        + s["insights"].get("highlights", [])
        + s["warnings"]
        + [c for pair in s["conflicts"] for c in pair]
        + s["risks"]
        + [c for m in s["matching"] for c in m["sources"]]
    ):
        if not c["text"] or c["text"] not in evidence.get(
            (c["id"], c["page"], c["document"]), ""
        ):
            raise ValueError("Unresolvable citation")
    return {"verified": True, "bid_ready": route(s) == "potential", **strategy(s)}


def route(s):
    statuses = {c["status"] for c in s["eligibility"]}
    if "unmet" in statuses:
        return "blocked"
    if (
        s["insights"]["mode"] in ("partial", "fallback")
        or s.get("partial")
        or s["conflicts"]
        or s["warnings"]
    ):
        return "unknown"
    return "potential" if statuses == {"met"} else "unknown"


messages = {
    "blocked": "Blocked pending remediation",
    "unknown": "Hold for evidence",
    "potential": "Potentially eligible · verify before bidding",
}
nodes = {
    "requirements": requirements,
    "risks": risks,
    "matching": matching,
    "eligibility": eligibility,
    "validate": validate,
}


def traced(fn):
    def run(state: State):
        with trace.get_tracer("pilot").start_as_current_span(fn.__name__):
            return fn(state)

    return run


def build():
    graph = StateGraph(State)
    for name, fn in nodes.items():
        graph.add_node(name, traced(fn))
    parallel = ["requirements", "risks", "matching"]
    graph.add_conditional_edges(
        START,
        lambda s: parallel if s.get("resume", "extract") == "extract" else s["resume"],
        parallel + ["eligibility", "validate"],
    )
    graph.add_edge(parallel, "eligibility")
    graph.add_edge("eligibility", "validate")
    for key, message in messages.items():
        graph.add_node(key, lambda s, msg=message: {"recommendation": msg})
        graph.add_edge(key, END)
    graph.add_conditional_edges("validate", route, list(messages))
    return graph.compile()


workflow = build()


def assess(snapshot):
    state = workflow.invoke(snapshot)
    return {k: v for k, v in state.items() if k not in snapshot}


def advance(snapshot, checkpoint):
    """Commit one stage at a time. Validation and routing share a transaction."""
    stage = (checkpoint or {}).get("next", "extract")
    prior = (checkpoint or {}).get("state", {})
    state = {**snapshot, **prior, "resume": stage}
    stream = workflow.stream(state, stream_mode="values")
    try:
        next(stream)  # input
        result = next(stream)
        if stage == "validate":
            result = next(stream)
    finally:
        stream.close()
    output = {
        k: v
        for k, v in result.items()
        if (k not in snapshot or k == "insights") and k != "resume"
    }
    return {
        "next": {
            "extract": "eligibility",
            "eligibility": "validate",
            "validate": "review",
        }[stage],
        "state": output,
    }
