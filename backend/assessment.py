import re
from datetime import date
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from opentelemetry import trace


class State(TypedDict, total=False):
    evidence: list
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
    return {
        "requirements": [
            c
            for c in mandatory
            if not re.search(
                r"\b(no .+ is required|not required|not mandatory|nicht erforderlich|need not)\b",
                c["text"],
                re.I,
            )
        ],
        "preferences": scan(
            s, r"\b(preferred|desirable|optional|wünschenswert|bevorzugt)\b"
        ),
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
            {"skill": skill, "sources": scan(s, re.escape(skill))}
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
                "status": status,
                "company_evidence": proof,
                "next_action": {
                    "met": "Verify the cited record",
                    "unknown": "Request company evidence",
                    "unmet": "Resolve the gap before bidding",
                }[status],
            }
        )
    return {"eligibility": checks}


def validate(s):
    for c in (
        s["requirements"]
        + s["preferences"]
        + s["risks"]
        + [c for m in s["matching"] for c in m["sources"]]
    ):
        if not any(
            row["id"] == c["id"]
            and row["page"] == c["page"]
            and row["document"] == c["document"]
            and c["text"] in row["text"]
            for row in s["evidence"]
        ):
            raise ValueError("Unresolvable citation")
    return {"verified": True}


def route(s):
    statuses = {c["status"] for c in s["eligibility"]}
    if "unmet" in statuses:
        return "blocked"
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
    output = {k: v for k, v in result.items() if k not in snapshot and k != "resume"}
    return {
        "next": {
            "extract": "eligibility",
            "eligibility": "validate",
            "validate": "review",
        }[stage],
        "state": output,
    }
