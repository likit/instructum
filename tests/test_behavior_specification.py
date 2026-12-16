import pytest

from instructum.exceptions import BehaviorSpecificationError
from instructum.testing import BehaviorSpecification, Expectation, Scenario


def scenario(name, sid=None, tags=None):
    return Scenario(name=name, id=sid, when=["review the document"], then=[Expectation(description="a decision is made")], tags=tags or [])


def test_add_get_order_iterate_and_filter_tags():
    spec = BehaviorSpecification("Review")
    first = scenario("First", "SC-1", ["validation", "negative"])
    second = scenario("Second", "SC-2", ["validation"])
    spec.add_scenario(first)
    spec.add_scenario(second)
    assert len(spec) == 2
    assert list(spec) == [first, second]
    assert spec.get_scenario("SC-2") is second
    assert spec.filter_by_tags(["validation", "negative"]) == [first]
    assert spec.filter_by_tags([]) == [first, second]
    with pytest.raises(BehaviorSpecificationError, match="duplicate scenario"):
        spec.add_scenario(scenario("Duplicate", "SC-1"))


def test_empty_spec_and_duplicate_constructor_ids():
    assert len(BehaviorSpecification("Empty")) == 0
    with pytest.raises(BehaviorSpecificationError, match="duplicate scenario"):
        BehaviorSpecification("Bad", scenarios=[scenario("One", "x"), scenario("Two", "x")])
