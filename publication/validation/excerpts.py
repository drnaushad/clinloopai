"""Tung et al., JMIR 2024, Table 1, doi:10.2196/57721. See external.json for credit.
Short original historical fragments, purposefully selected post hoc. No model tuning.
"""

import json
from publication.atlas.score import rules
from publication.atlas.review import suggestion
from publication.nature.language import choice

TEXT = {
    "3": "Incidental pancreatic lesion on imaging and was referred to general surgery for further evaluation",
    "5": "was referred to cardiology for further assessment",
}


def evaluate():
    return {
        k: {f.__name__: f(text) for f in (rules, suggestion, choice)}
        for k, text in TEXT.items()
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=1))
