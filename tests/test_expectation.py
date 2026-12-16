import pytest

from instructum.exceptions import ExpectationError
from instructum.testing import Expectation


def test_expectation_variants_and_nested_parameters():
    natural = Expectation("The answer should sound professional.")
    custom = Expectation("Result is valid", evaluator="my_custom_rule", parameters={"nested": {"values": [1, 2]}}, required=False)
    assert natural.evaluator is None
    assert custom.evaluator == "my_custom_rule"
    assert custom.parameters["nested"]["values"] == [1, 2]
    assert not custom.required


def test_expectation_validates_description():
    with pytest.raises(ExpectationError, match="description"):
        Expectation("  ")
