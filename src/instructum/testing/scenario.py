"""Given-When-Then behavioral scenario."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from instructum.exceptions import ScenarioError
from instructum.testing._serialization import from_json, reject_unknown, to_json
from instructum.testing.expectation import Expectation
from instructum.testing.fixture import Fixture


def _validate_steps(steps: list[str], label: str) -> None:
    if not isinstance(steps, list) or any(not isinstance(step, str) or not step.strip() for step in steps):
        raise ScenarioError(f"scenario {label} steps must be a list of non-empty strings")


def _check_ids(items: list[Any], label: str) -> None:
    ids = [item.id for item in items if item.id is not None]
    if len(ids) != len(set(ids)):
        raise ScenarioError(f"duplicate {label} id in scenario")


@dataclass
class Scenario:
    name: str
    given: list[str] = field(default_factory=list)
    when: list[str] = field(default_factory=list)
    then: list[Expectation] = field(default_factory=list)
    id: str | None = None
    description: str = ""
    tags: list[str] = field(default_factory=list)
    fixtures: list[Fixture] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ScenarioError("scenario name must be a non-empty string")
        if self.id is not None and (not isinstance(self.id, str) or not self.id.strip()):
            raise ScenarioError("scenario id must be a non-empty string when provided")
        if not isinstance(self.description, str):
            raise ScenarioError("scenario description must be a string")
        _validate_steps(self.given, "Given")
        _validate_steps(self.when, "When")
        if not self.when:
            raise ScenarioError("scenario must include at least one When step")
        if not isinstance(self.then, list) or not self.then or any(not isinstance(item, Expectation) for item in self.then):
            raise ScenarioError("scenario must include at least one Expectation")
        if not isinstance(self.fixtures, list) or any(not isinstance(item, Fixture) for item in self.fixtures):
            raise ScenarioError("scenario fixtures must be Fixture instances")
        if not isinstance(self.tags, list) or any(not isinstance(tag, str) for tag in self.tags):
            raise ScenarioError("scenario tags must be a list of strings")
        if not isinstance(self.metadata, dict):
            raise ScenarioError("scenario metadata must be a dictionary")
        _check_ids(self.then, "expectation")
        _check_ids(self.fixtures, "fixture")

    def add_expectation(self, expectation: Expectation) -> None:
        if not isinstance(expectation, Expectation):
            raise ScenarioError("expectation must be an Expectation")
        if expectation.id is not None and any(item.id == expectation.id for item in self.then):
            raise ScenarioError(f"duplicate expectation id {expectation.id!r} in scenario")
        self.then.append(expectation)

    def add_fixture(self, fixture: Fixture) -> None:
        if not isinstance(fixture, Fixture):
            raise ScenarioError("fixture must be a Fixture")
        if any(item.id == fixture.id for item in self.fixtures):
            raise ScenarioError(f"duplicate fixture id {fixture.id!r} in scenario")
        self.fixtures.append(fixture)

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "given": self.given, "when": self.when, "then": [item.to_dict() for item in self.then], "id": self.id, "description": self.description, "tags": self.tags, "fixtures": [item.to_dict() for item in self.fixtures], "metadata": self.metadata}

    def to_json(self) -> str:
        return to_json(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Scenario":
        reject_unknown(data, {"name", "given", "when", "then", "id", "description", "tags", "fixtures", "metadata"}, "scenario")
        values = dict(data)
        if "then" in values:
            values["then"] = [Expectation.from_dict(item) for item in values["then"]]
        if "fixtures" in values:
            values["fixtures"] = [Fixture.from_dict(item) for item in values["fixtures"]]
        return cls(**values)

    @classmethod
    def from_json(cls, value: str) -> "Scenario":
        return from_json(value, cls.from_dict)
