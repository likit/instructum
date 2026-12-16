from instructum import Instruction


def test_direct_instantiation_and_independent_metadata():
    first = Instruction(content="  Keep this content.  ", metadata={"nested": {"x": 1}})
    second = Instruction(content="second")
    assert first.content == "  Keep this content.  "
    assert "Instruction(" in repr(first)
    first.metadata["new"] = True
    assert "new" not in second.metadata


def test_rejects_empty_content():
    import pytest

    with pytest.raises(ValueError, match="non-empty"):
        Instruction(content=" \n ")
