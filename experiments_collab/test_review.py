import pytest
from .review import project_review
from .collaborate import project, cohort


def test_unlinked_never_credited():
    for doc in cohort().values():
        result = project(doc, [])
        projection = project_review(doc, result)
        assert len(projection["model_failures"]) == 15
        assert not projection["authorizes_closure"]
        for edge in result["graph"]["edges"]:
            if "mention" not in edge:
                assert edge["id"] in projection["review_only_edge_ids"]


def test_review_integrity():
    doc = cohort()["en-01"]
    t = project(doc, [])
    t["graph"]["edges"][0]["source"] = "DiagnosticReport/other"
    assert not project_review(doc, t)["source_linked_edge_ids"]
    t["evidence"][0]["quote"] = "Edited"
    with pytest.raises(ValueError):
        project_review(doc, t)
    with pytest.raises(ValueError):
        project_review(cohort()["ko-01"], t)
