import pytest

from instructum import Executor, Instruction


class FixedAdapter:
    model = "evaluation-test-model"

    def __init__(self, output="sample output"):
        self.output = output

    def chat(self, messages):
        return self.output


@pytest.fixture
def make_execution():
    def make(output="sample output"):
        return Executor(FixedAdapter(output)).run(Instruction(content="Test instruction"), "test input")
    return make
