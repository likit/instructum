"""Demonstrate reusable behavior data without executing an LLM."""

from pathlib import Path

from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario


ROOT = Path(__file__).parent


def decision_expectations(decision: str, required_fields: list[str]) -> list[Expectation]:
    expectations = [
        Expectation(
            id="EXP-DECISION",
            description=f"The document should be {decision}",
            evaluator="json_field_equals",
            parameters={"field": "decision", "value": decision},
        )
    ]
    expectations.extend(
        Expectation(
            id=f"EXP-MISSING-{index}",
            description=f"Missing field {field!r} should be identified",
            evaluator="contains",
            parameters={"text": field},
        )
        for index, field in enumerate(required_fields, start=1)
    )
    return expectations


specification = BehaviorSpecification(
    id="BS-DOC-REVIEW",
    name="Document completeness review",
    description="Check required document fields and reject incomplete documents.",
    instruction_id="INS-DOC-REVIEW",
    version="1.0",
    tags=["document-review", "completeness"],
    scenarios=[
        Scenario(
            id="SC-COMPLETE", name="Complete document", given=["A document with all required fields"],
            when=["The document is reviewed for completeness"],
            then=decision_expectations("accepted", []),
            fixtures=[Fixture("FIX-COMPLETE", path="fixtures/complete-document.txt")], tags=["positive"],
        ),
        Scenario(
            id="SC-AUTHOR", name="Missing author", given=["A document without an author"],
            when=["The document is reviewed for completeness"],
            then=decision_expectations("rejected", ["author"]),
            fixtures=[Fixture("FIX-AUTHOR", path="fixtures/missing-author.txt")], tags=["negative", "validation"],
        ),
        Scenario(
            id="SC-VERSION", name="Missing version number", given=["A document without a version number"],
            when=["The document is reviewed for completeness"],
            then=decision_expectations("rejected", ["version"]),
            fixtures=[Fixture("FIX-VERSION", path="fixtures/missing-version.txt")], tags=["negative", "validation"],
        ),
        Scenario(
            id="SC-MULTIPLE", name="Multiple missing fields", given=["A document missing title, version, and effective date"],
            when=["The document is reviewed for completeness"],
            then=decision_expectations("rejected", ["title", "version", "effective date"]),
            fixtures=[Fixture("FIX-MULTIPLE", path="fixtures/multiple-missing.txt")], tags=["negative", "validation"],
        ),
        Scenario(
            id="SC-EMPTY", name="Empty document", given=["An empty document"],
            when=["The document is reviewed for completeness"],
            then=decision_expectations("rejected", ["title", "author", "version", "effective date"]),
            fixtures=[Fixture("FIX-EMPTY", path="fixtures/empty-document.txt")], tags=["negative", "validation"],
        ),
    ],
)

validation_scenarios = specification.filter_by_tags(["validation"])
for scenario in validation_scenarios:
    print(f"{scenario.id}: {scenario.name}")
    for expectation in scenario.then:
        print(f"  Then: {expectation.description}")

serialized = specification.to_json()
restored = BehaviorSpecification.from_json(serialized)
print(f"Restored {len(restored)} scenarios from JSON")
