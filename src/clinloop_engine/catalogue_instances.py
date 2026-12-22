"""Synthetic source mentions only. No cross-report identity or clinical closure."""

import hashlib
import json
import re

from . import catalogue_evidence as v7
from .breast_extraction import _laterality
from .second_reader import CATEGORIES, PROMPT, read_report

VERSION = "catalogue-instances-v8"
_LABEL = re.compile(
    r"(?<!\w)(lesion|specimen|병변|검체)\s+([a-z]|[0-9]{1,4})\s*[:：]", re.I
)
_SECTION = re.compile(
    r"^(findings?|소견|conclusion|impression|결론|판독)\s*[:：]\s*", re.I
)
_SUMMARY = re.compile(r"^(?:conclusion|impression|결론|판독)\s*[:：]", re.I)
_AMBIGUOUS = re.compile(
    r"\b(?:vs|versus|or|bilateral|either|contralateral|ipsilateral)\b|양측|또는|반대쪽",
    re.I,
)
_MULTI = """There may be multiple findings in the SAME category. Select every distinct supported
target or finding with its own object. For a repeated statement select one source only.
Do not combine opposing sides or distinct specimen or lesion labels. Do not infer identity.
같은 범주라도 서로 다른 병변이나 검체는 각각 선택하세요. 같은 소견의 반복은 한 번만 선택하세요.
"""


def _relation(cat, a, b):
    """Pairwise local evidence only. Unknown is never a merge."""
    labels = [_LABEL.findall(line) for line in (a, b)]
    if any(len(x) > 1 for x in labels) or any(_AMBIGUOUS.search(s) for s in (a, b)):
        return "unknown"
    if any(labels):
        if not all(labels):
            return "unknown"
        (kind, first), (other, second) = (x[0] for x in labels)
        if kind.casefold() != other.casefold():
            return "unknown"
        if first.casefold() != second.casefold():
            return "distinct"
        # Corroboration requires identical labelled text across explicit sections.
        if (
            _SECTION.match(a)
            and _SECTION.match(b)
            and bool(_SUMMARY.match(a)) != bool(_SUMMARY.match(b))
            and _SECTION.sub("", a) == _SECTION.sub("", b)
        ):
            return "repeat"
        return "unknown"
    if cat == "critical_finding":
        x, y = (v7._critical_findings(s) for s in (a, b))
        if len(x) == len(y) == 1:
            if x[0]["id"] != y[0]["id"]:
                return "distinct"
            if {_laterality(a), _laterality(b)} == {"left", "right"}:
                return "distinct"
    return "unknown"


def _supports(category, line):
    if v7.supported(category, line):
        return True
    # The modality recognizer expects an imperative at sentence start.
    # Only strip a complete label, never a modifier or assertion.
    body = _SECTION.sub("", line.strip())
    label = _LABEL.match(body)
    return bool(
        category == "imaging_followup"
        and label
        and not v7._VETO.search(line)
        and v7.supported(category, body[label.end() :].strip())
    )


def _segments(text):
    for match in re.finditer(r"[^\r\n]+", text):
        line = match.group()
        if not line.strip():
            continue
        # Split only independently supported, unambiguous clauses. Never separate
        # a qualifier, predicate or history heading from the rest of its line.
        parts = list(re.finditer(r"[^;；]+", line))
        if (
            len(parts) == 2
            and len(line) <= 300
            and not v7._VETO.search(line)
            and not v7._HISTORY.match(line.strip())
            and not v7._INLINE_INDICATION.match(line.strip())
        ):
            a, b = (p.group().strip() for p in parts)
            if any(
                _supports(c, a) and _supports(c, b) and _relation(c, a, b) == "distinct"
                for c in CATEGORIES
            ):
                for part in parts:
                    yield match.start() + part.start(), part.group()
                continue
        yield match.start(), line


def _verified(text, category, start, line):
    """Reuse the unchanged reader's full-document checks separately per span."""
    quote = v7._context_quote(category, line, text[start + len(line) :])

    def local(*_):
        return {"text": json.dumps({"items": [{"category": category, "quote": quote}]})}

    check = read_report(text, local)
    if not check.get("available") or not check["items"]:
        return None
    item = check["items"][0]
    return None if item["context_flagged"] or item["source_ambiguous"] else item


def read_instances(text, model):
    compact = getattr(model, "compact_catalogue", False) is True
    evidence, verified, selected, rejected = {}, {}, set(), []
    screened = []

    def generate(prompt, _system):
        if prompt != PROMPT + text:
            raise ValueError("No reversible source map")
        lines = list(_segments(text))
        pairs = v7.candidate_pairs(text, lines, supports=_supports)
        if len(pairs) > 30:
            raise ValueError("Selection budget exceeded")
        numbered = "\n".join(f"[{i}] {line}" for i, (_, line) in enumerate(lines, 1))
        choices = []
        for cat, idx in (pairs if compact else reversed(pairs)):
            start, line = lines[idx - 1]
            if v7._CONTINUATION.match(text[start + len(line) :]):
                tail = text[start + len(line) :].strip()
                # Corrections or qualified continuations require reconciliation.
                direct = re.fullmatch(
                    r"(?:(?:is |was |has been )?(?:not (?:seen|evident|confirmed|identified|detected|demonstrated)|excluded|ruled out)"
                    r"|(?:관찰되지|보이지|확인되지)\s*(?:않음|않습니다)|없음|배제됨)[.]?",
                    tail,
                    re.I,
                )
                screened.append((cat, idx, "denial" if direct else "context"))
                continue
            item = _verified(text, cat, start, line)
            if item is None:
                screened.append((cat, idx, "context"))
                continue
            key = cat, idx
            verified[key] = item
            evidence[key] = dict(
                category=cat,
                span_id=idx,
                quote=line,
                source_start=start,
                source_end=start + len(line),
                human_review_required=True,
                identity_verified=False,
            )
            choice = f"{cat} @ {idx}"
            if not compact:
                anchor = json.dumps(
                    dict(category=cat, span_id=idx), separators=(",", ":")
                )
                choice += f" {anchor} | {json.dumps(line,ensure_ascii=False)}"
            choices.append(choice)
        instructions = v7.COMPACT_INSTRUCTIONS if compact else v7.INSTRUCTIONS
        if len({cat for cat, _ in evidence}) < len(evidence):
            instructions = (
                _MULTI
                + "Return category and integer span_id from the report. Exclude uncertain, historical and negative statements. Empty items are valid.\n"
            )
        response = model(
            instructions
            + "Report:\n"
            + numbered
            + "\nCandidates:\n"
            + ("\n".join(choices) or "(none)"),
            v7.SYSTEM,
        )
        if (
            response.get("error")
            or response.get("done") is False
            or response.get("done_reason", "stop") != "stop"
        ):
            raise ValueError("Incomplete response")
        data = v7.strict_object(response["text"])
        if (
            set(data) != {"items"}
            or type(data["items"]) is not list
            or len(data["items"]) > 30
        ):
            raise ValueError("Malformed selection")
        for entry in data["items"]:
            if type(entry) is not dict or set(entry) != {"category", "span_id"}:
                raise ValueError("Malformed proposal")
            cat, idx = entry["category"], entry["span_id"]
            if (
                cat not in CATEGORIES
                or type(idx) is not int
                or not 1 <= idx <= len(lines)
            ):
                raise ValueError("Invalid source selection")
            key = cat, idx
            if key not in verified:
                rejected.append("unsupported_or_context")
            elif key in selected:
                rejected.append("duplicate_proposal")
            else:
                selected.add(key)
        # Only verified, selected mentions are reconciled below. Returning no
        # category-level items prevents the legacy reader collapsing them again.
        return dict(response, text='{"items":[]}')

    result = read_report(text, generate)
    if not result.get("available"):
        return result
    digest = hashlib.sha256(text.encode()).hexdigest()

    def relation(a, b):
        kind = _relation(a["category"], a["quote"], b["quote"])
        if kind == "repeat":
            left, right = sorted((a, b), key=lambda v: v["source_start"])
            if text[left["source_end"] : right["source_start"]].strip():
                return "unknown"
        return kind

    kept, retained = [], set()
    corroborating = 0
    for key in sorted(selected, key=lambda k: (k[1], k[0])):
        cat, idx = key
        span = evidence[key]
        previous = [it for it in kept if it["category"] == cat]
        relations = [relation(it, span) for it in previous]
        if "unknown" in relations or relations.count("repeat") > 1:
            rejected.append("unresolved_identity")
            continue
        if "repeat" in relations:
            previous[relations.index("repeat")]["supporting_spans"].append(span)
            corroborating += 1
        else:
            item = {**verified[key], **span}
            item.update(
                mention_id=f"{digest}:{cat}:{span['source_start']}:{span['source_end']}",
                supporting_spans=[],
            )
            kept.append(item)
        retained.add(key)
    review = []
    for key in sorted(evidence.keys() - retained):
        cat, idx = key
        matches = [
            it
            for it in kept
            if it["category"] == cat and relation(it, evidence[key]) == "repeat"
        ]
        if len(matches) == 1 and key not in selected:
            matches[0]["supporting_spans"].append(dict(evidence[key], proposed=False))
        else:
            review.append(dict(evidence[key], proposed=key in selected))
    result.update(
        items=kept,
        screened=screened,
        review_spans=review,
        corroborating=corroborating,
        unselected_categories=sorted(
            {k[0] for k in evidence} - {k[0] for k in retained}
        ),
        rejection_reasons=rejected,
        prompt_version=VERSION,
        clinical_use_authorized=False,
        selection_format="compact" if compact else "anchored",
        dropped=len(rejected),
        verification_incomplete=bool(
            review or rejected or any(reason == "context" for _, _, reason in screened)
        ),
        authorizes_closure=False,
    )
    return result
