from .lab import counterfactual
import copy, pytest


@pytest.mark.parametrize("lang", ["one_procedure_both", "korean"])
def test_withdrawal(lang):
    counterfactual()
    from t07_cases import SOURCE, AS_OF, make_case
    from src.clinloop_engine.research_pipeline import analyse_snapshot

    b = make_case(lang)[2]

    def result(x):
        s = analyse_snapshot(x, SOURCE, "p", as_of=AS_OF).to_dict()
        assert not s["authorizes_closure"]
        return s["detector"]["rows"][0]["status"]

    assert result(b) == "supported"
    for mode in ["remove", "void", "change_target", "move_after_cutoff", "earlier"]:
        alt = copy.deepcopy(b)
        p = next(
            e for e in alt["entry"] if e["resource"]["resourceType"] == "Procedure"
        )
        if mode == "remove":
            alt["entry"].remove(p)
        if mode == "void":
            p["resource"]["status"] = "entered-in-error"
        if mode == "change_target":
            for x in p["resource"]["extension"]:
                if x["url"].endswith(":target"):
                    x["valueReference"]["reference"] = "BodyStructure/C"
        if mode == "move_after_cutoff":
            p["resource"]["performedDateTime"] = "2027-05-02T00:00:00Z"
        if mode == "earlier":
            p["resource"]["performedDateTime"] = "2025-05-02T00:00:00Z"
        assert result(alt) != "supported"
    assert result(b) == "supported"
