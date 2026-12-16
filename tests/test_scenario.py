import pytest

from instructum.exceptions import ScenarioError
from instructum.testing import Expectation, Fixture, Scenario


def test_scenario_steps_and_programmatic_additions():
    scenario = Scenario(name="Check", given=["condition 1", "condition 2"], when=["action 1", "action 2"], then=[Expectation("outcome 1"), Expectation("outcome 2")])
    scenario.add_expectation(Expectation("third outcome", id="E3"))
    scenario.add_fixture(Fixture(id="F1", content=""))
    scenario.add_fixture(Fixture(id="F2", content="ไทย"))
    assert len(scenario.then) == 3
    assert len(scenario.fixtures) == 2


@pytest.mark.parametrize("kwargs, message", [
    ({"when": []}, "When"),
    ({"then": []}, "Expectation"),
    ({"given": [" "]}, "Given"),
    ({"when": ["\t"]}, "When"),
])
def test_scenario_validation(kwargs, message):
    values = {"name": "Invalid", "when": ["act"], "then": [Expectation("expected")], **kwargs}
    with pytest.raises(ScenarioError, match=message):
        Scenario(**values)


def test_duplicate_expectation_and_fixture_ids():
    with pytest.raises(ScenarioError, match="duplicate expectation"):
        Scenario("Bad", when=["act"], then=[Expectation("one", id="e"), Expectation("two", id="e")])
    scenario = Scenario("Good", when=["act"], then=[Expectation("expected", id="e")])
    scenario.add_fixture(Fixture("f", content="one"))
    with pytest.raises(ScenarioError, match="duplicate fixture"):
        scenario.add_fixture(Fixture("f", content="two"))
    with pytest.raises(ScenarioError, match="duplicate expectation"):
        scenario.add_expectation(Expectation("again", id="e"))
