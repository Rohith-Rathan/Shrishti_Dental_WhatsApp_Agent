"""T-DATA-01 / FR-066: runtime knowledge files are identical to the supplied originals."""

import pytest

from tests.conftest import DATA_DIR, DOCS_DIR


@pytest.mark.parametrize("name", ["clinic_knowledge.md", "campaigns.md"])
def test_runtime_copy_matches_docs(name: str) -> None:
    original = DOCS_DIR / name
    if not original.exists():
        pytest.skip("docs/ not present (backend-only checkout)")
    normalize = lambda b: b.replace(b"\r\n", b"\n")  # noqa: E731 - tolerate git autocrlf
    assert normalize((DATA_DIR / name).read_bytes()) == normalize(original.read_bytes())
