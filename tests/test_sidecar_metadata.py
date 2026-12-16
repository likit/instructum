import pytest

from instructum import Instruction, InvalidMetadataError


def test_sidecar_precedence_nested_metadata_and_explicit_override(tmp_path):
    path = tmp_path / "review.md"
    path.write_text('+++\nid = "embedded"\ntitle = "Embedded"\nversion = "1"\ntags = ["embedded"]\n+++\nReview.', encoding="utf-8")
    path.with_suffix(".toml").write_text('id = "sidecar"\ntitle = "Sidecar"\nversion = "2"\nstatus = "approved"\n[author]\ndepartment = "Quality"\n', encoding="utf-8")
    instruction = Instruction.from_file(path, id="explicit", version="3", metadata={"tags": ["explicit"]})
    assert instruction.id == "explicit"
    assert instruction.title == "Sidecar"
    assert instruction.version == "3"
    assert instruction.metadata["status"] == "approved"
    assert instruction.metadata["author"]["department"] == "Quality"
    assert instruction.metadata["tags"] == ["explicit"]


def test_sidecar_invalid_and_reserved_keys(tmp_path):
    path = tmp_path / "review.txt"
    path.write_text("Review")
    sidecar = path.with_suffix(".toml")
    sidecar.write_text("title = [")
    with pytest.raises(InvalidMetadataError, match="Invalid TOML"):
        Instruction.from_file(path)
    sidecar.write_text('content = "replace"')
    with pytest.raises(InvalidMetadataError, match="reserved"):
        Instruction.from_file(path)


def test_explicit_metadata_cannot_replace_source_or_provenance(tmp_path):
    path = tmp_path / "review.txt"
    path.write_text("Review")
    with pytest.raises(InvalidMetadataError, match="reserved"):
        Instruction.from_file(path, metadata={"source": "fake"})
