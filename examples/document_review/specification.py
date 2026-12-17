"""Reusable scenarios for the example document review instruction."""

from pathlib import Path

from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario


HERE = Path(__file__).parent


def _scenario(sid, name, filename, decision, missing):
    return Scenario(
        id=sid,
        name=name,
        given=[name],
        when=["The document is reviewed for required fields"],
        then=[
            Expectation("The decision is correct", id=f"{sid}-DECISION", evaluator="json_field_equals", parameters={"field": "decision", "value": decision}),
            Expectation("Missing fields are identified in canonical order", id=f"{sid}-MISSING", evaluator="json_field_equals", parameters={"field": "missing_fields", "value": missing}),
        ],
        fixtures=[Fixture(f"{sid}-FIX", path=f"fixtures/{filename}")],
    )


specification = BehaviorSpecification(
    id="BS-DOC-REVIEW", name="Document completeness review", version="1.0",
    instruction_id="INS-DOC-REVIEW", scenarios=[
        _scenario("SC-COMPLETE", "Complete document", "complete.txt", "accepted", []),
        _scenario("SC-AUTHOR", "Missing author", "missing-author.txt", "rejected", ["author"]),
        _scenario("SC-VERSION", "Missing version", "missing-version.txt", "rejected", ["version"]),
        _scenario("SC-MULTIPLE", "Multiple missing fields", "multiple-missing.txt", "rejected", ["title", "version", "effective_date"]),
        _scenario("SC-EMPTY", "Empty document", "empty.txt", "rejected", ["title", "author", "version", "effective_date"]),
    ],
)
