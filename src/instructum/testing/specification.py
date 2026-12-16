"""Collections of reusable behavioral scenarios."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterator

from instructum.exceptions import BehaviorSpecificationError
from instructum.testing._serialization import from_json, reject_unknown, to_json
from instructum.testing.scenario import Scenario


@dataclass
class BehaviorSpecification:
    name: str
    description: str = ""
    scenarios: list[Scenario] = field(default_factory=list)
    id: str | None = None
    version: str | None = None
    instruction_id: str | None = None
    tags: list[str] = field(default_factory=list)
    source: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise BehaviorSpecificationError("behavior specification name must be a non-empty string")
        for label, value in (("id", self.id), ("version", self.version), ("instruction_id", self.instruction_id), ("source", self.source)):
            if value is not None and not isinstance(value, str):
                raise BehaviorSpecificationError(f"{label} must be a string or None")
        if not isinstance(self.description, str):
            raise BehaviorSpecificationError("description must be a string")
        if not isinstance(self.scenarios, list) or any(not isinstance(s, Scenario) for s in self.scenarios):
            raise BehaviorSpecificationError("scenarios must be a list of Scenario instances")
        if not isinstance(self.tags, list) or any(not isinstance(tag, str) for tag in self.tags):
            raise BehaviorSpecificationError("tags must be a list of strings")
        if not isinstance(self.metadata, dict):
            raise BehaviorSpecificationError("metadata must be a dictionary")
        self._check_scenario_ids()

    def _check_scenario_ids(self) -> None:
        ids = [scenario.id for scenario in self.scenarios if scenario.id is not None]
        if len(ids) != len(set(ids)):
            raise BehaviorSpecificationError("duplicate scenario id in behavior specification")

    def add_scenario(self, scenario: Scenario) -> None:
        if not isinstance(scenario, Scenario):
            raise BehaviorSpecificationError("scenario must be a Scenario")
        if scenario.id is not None and any(item.id == scenario.id for item in self.scenarios):
            raise BehaviorSpecificationError(f"duplicate scenario id {scenario.id!r}")
        self.scenarios.append(scenario)

    def get_scenario(self, scenario_id: str) -> Scenario:
        for scenario in self.scenarios:
            if scenario.id == scenario_id:
                return scenario
        raise KeyError(scenario_id)

    def filter_by_tags(self, tags: list[str]) -> list[Scenario]:
        """Return scenarios that contain every requested tag, preserving order.

        An empty tag list matches every scenario; tags use exact, case-sensitive
        membership and scenario order is unchanged.
        """
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            raise TypeError("tags must be a list of strings")
        wanted = set(tags)
        return [scenario for scenario in self.scenarios if wanted.issubset(set(scenario.tags))]

    def __iter__(self) -> Iterator[Scenario]:
        return iter(self.scenarios)

    def __len__(self) -> int:
        return len(self.scenarios)

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description, "scenarios": [scenario.to_dict() for scenario in self.scenarios], "id": self.id, "version": self.version, "instruction_id": self.instruction_id, "tags": self.tags, "source": self.source, "metadata": self.metadata}

    def to_json(self) -> str:
        return to_json(self.to_dict())

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BehaviorSpecification":
        reject_unknown(data, {"name", "description", "scenarios", "id", "version", "instruction_id", "tags", "source", "metadata"}, "behavior specification")
        values = dict(data)
        if "scenarios" in values:
            values["scenarios"] = [Scenario.from_dict(item) for item in values["scenarios"]]
        return cls(**values)

    @classmethod
    def from_json(cls, value: str) -> "BehaviorSpecification":
        return from_json(value, cls.from_dict)
