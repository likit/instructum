import pytest

from instructum.testing import BehaviorSpecification, Expectation, Fixture, Scenario


def sample():
    scenario = Scenario(
        id="SC-1", name="เอกสารไม่ครบ", given=["เอกสารขาดผู้เขียน"], when=["ตรวจสอบ"],
        then=[Expectation("ปฏิเสธ", id="E1", evaluator="custom", parameters={"field": "decision", "expected": {"value": "rejected"}})],
        fixtures=[Fixture("F1", path="fixtures/input.txt")], tags=["validation"], metadata={"local": {"ok": True}},
    )
    return BehaviorSpecification("ตรวจสอบเอกสาร", scenarios=[scenario], metadata={"origin": "test"})


def test_dict_and_json_round_trip_nested_types_and_unicode():
    original = sample()
    restored_dict = BehaviorSpecification.from_dict(original.to_dict())
    restored_json = BehaviorSpecification.from_json(original.to_json())
    for restored in (restored_dict, restored_json):
        assert isinstance(restored.scenarios[0], Scenario)
        assert isinstance(restored.scenarios[0].then[0], Expectation)
        assert isinstance(restored.scenarios[0].fixtures[0], Fixture)
        assert restored.scenarios[0].fixtures[0].path == "fixtures/input.txt"
        assert restored.scenarios[0].then[0].parameters["expected"]["value"] == "rejected"
        assert restored.scenarios[0].given == ["เอกสารขาดผู้เขียน"]
    assert "ตรวจสอบเอกสาร" in original.to_json()


def test_invalid_data_is_not_silently_discarded():
    with pytest.raises(ValueError, match="Unknown behavior specification field"):
        BehaviorSpecification.from_dict({"name": "bad", "typo": 1})
    with pytest.raises(Exception):
        BehaviorSpecification.from_dict({"name": "bad", "scenarios": [{"name": "missing when"}]})
