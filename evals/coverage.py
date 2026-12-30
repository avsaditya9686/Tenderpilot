"""Score annotated source lines. Run with python -m evals.coverage [local.json]."""

import json
import sys
from pathlib import Path
from backend.assessment import assess


def evaluate(rows):
    evidence = [
        dict(id=i, document=row["document"], page=row["page"], text=row["text"])
        for i, row in enumerate(rows)
    ]
    expected = {i for i, row in enumerate(rows) if row["mandatory"]}
    result = assess({"skills": [], "evidence": evidence})
    insights = result["insights"]
    print(
        "Model coverage",
        insights["mode"],
        insights.get("analysed", 0),
        "/",
        insights.get("available", len(rows)),
    )
    for name, items in [
        ("Requirements", result["requirements"]),
        ("Model", insights.get("mandatory", [])),
    ]:
        found = {item["id"] for item in items}
        print(
            name,
            "correct",
            len(found & expected),
            "expected",
            len(expected),
            "selected",
            len(found),
            "false positives",
            sorted(found - expected),
            "missed",
            sorted(expected - found),
        )
    citations = (
        result["requirements"] + result["risks"] + insights.get("highlights", [])
    )

    def verified(c):
        source = evidence[c["id"]]
        return (
            c["page"] == source["page"]
            and c["document"] == source["document"]
            and c["text"] in source["text"]
        )

    print("Exact source matches", sum(map(verified, citations)), "/", len(citations))
    return insights


if __name__ == "__main__":
    if len(sys.argv) > 1:
        evaluate(json.loads(Path(sys.argv[1]).read_text()))
    else:
        rows = [
            dict(
                document=1,
                page=i,
                text=f"Section {i} describes project background.",
                mandatory=False,
            )
            for i in range(1, 24)
        ]
        rows.extend(
            [
                dict(
                    document=1,
                    page=24,
                    text="Bidders must provide a security certificate.",
                    mandatory=True,
                ),
                dict(
                    document=2,
                    page=1,
                    text="Anbieter müssen eine Versicherung nachweisen.",
                    mandatory=True,
                ),
                dict(
                    document=2,
                    page=2,
                    text="Cloud hosting is optional.",
                    mandatory=False,
                ),
            ]
        )
        evaluate(rows)
