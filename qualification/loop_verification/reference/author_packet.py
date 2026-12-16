"""Synthetic source-first T13 fixtures. Keep separate from implementation work.

Expectations are engineering examples authored by one agent. The two reviewer
slots simulate the integrity schema only. No clinical annotation is implied.
"""
import hashlib
import json
from pathlib import Path

from check_reference import checks
from references import item, revision
from src.validation.reference_integrity import digest, freeze_reference

HERE = Path(__file__).resolve().parent
CORE = "core_needle_biopsy"
FINE = "fine_needle_aspiration"
BIOPSY = "biopsy_unspecified"
cases = []


def add(cid: str, language: str, family: str, lines: list[str], labels: list[tuple],
        split: str = "evaluation") -> None:
    """Anchor each authored observation to its original Unicode segments."""
    parts = [line + "\n" for line in lines]
    text = "".join(parts)
    offsets = [len("".join(parts[:i])) for i in range(len(parts))]
    refs = []
    for n, (label, action, episode, deadline, indices) in enumerate(labels, start=1):
        anchors = [dict(start=offsets[i], end=offsets[i]+len(parts[i]), quote=parts[i]) for i in indices]
        refs.append(dict(id=f"{cid}-ref-{n}", label=label, action=action, episode=episode,
                         deadline=deadline, evidence=anchors))
    cases.append(dict(id=cid, language=language, split=split, patient="lv-subject-"+cid,
                      source=["lv-synthetic", "documentary"], template_family=family,
                      documents=[dict(local_id="lv-report-"+cid, version="1", text=text,
                                      text_status="complete")], reference_instances=refs))


add("LD01", "en", "brief-measurement", [
    "Left breast lesion H measures 13 mm.",
    "Core needle biopsy of lesion H is recommended.",
    "For core needle biopsy of lesion H: episode Encounter/lvhd; deadline 2027-08-03T13:15:00+09:00.",
], [("H", CORE, "Encounter/lvhd", "2027-08-03T13:15:00+09:00", [0, 1, 2])], "development")

add("LD02", "ko", "brief-location", [
    "우측 유방 3시 방향에 병변 바가 있습니다. 크기는 7 mm입니다.",
    "병변 바에 대한 세침 흡인을 권고합니다.",
    "병변 바의 세침 흡인 메타데이터: 에피소드 Encounter/lvbd; 기한 2027-08-04T14:45:00+09:00.",
], [("바", FINE, "Encounter/lvbd", "2027-08-04T14:45:00+09:00", [0, 1, 2])], "development")

add("LE01", "en", "contralateral-exclusion", [
    "Bilateral examination, final report.",
    "Right breast lesion J measures 10 mm near the areola.",
    "Left breast mass K measures 15 mm.",
    "Fine needle aspiration of lesion J is not recommended.",
    "Core needle biopsy of mass K is recommended.",
    "For core needle biopsy of mass K: episode Encounter/lvk; deadline 2027-09-06T10:15:00+09:00.",
], [("K", CORE, "Encounter/lvk", "2027-09-06T10:15:00+09:00", [2, 4, 5])])

add("LE02", "en", "paired-same-method", [
    "Findings by clock position",
    "Right breast mass L measures 9 mm at 2 o'clock.",
    "Right breast mass M measures 11 mm at 7 o'clock.",
    "Recommendations",
    "Biopsy of mass M is recommended.",
    "Biopsy of mass L is recommended.",
    "Scheduling notes",
    "For biopsy of mass L: episode Encounter/lvl; deadline 2027-09-07T08:45:00+09:00.",
    "For biopsy of mass M: episode Encounter/lvm; deadline 2027-09-07T16:15:00+09:00.",
], [("M", BIOPSY, "Encounter/lvm", "2027-09-07T16:15:00+09:00", [2, 4, 8]),
    ("L", BIOPSY, "Encounter/lvl", "2027-09-07T08:45:00+09:00", [1, 5, 7])])

add("LE03", "en", "archive-only", [
    "Breast imaging report, signed.",
    "History from 2021 mentions a completed core needle biopsy of a left breast mass.",
    "Today's comparison shows no residual mass or new lesion.",
    "No additional biopsy is recommended.",
], [])

add("LE04", "en", "incompatible-scheduling", [
    "Left breast lesion E measures 6 mm in the lower outer quadrant.",
    "Fine needle aspiration of lesion E is recommended.",
    "Two scheduling entries remain in the file. Neither has been confirmed.",
    "For fine needle aspiration of lesion E: episode Encounter/lve1; deadline 2027-09-08T12:00:00+09:00.",
    "For fine needle aspiration of lesion E: episode Encounter/lve2; deadline 2027-09-09T11:00:00+09:00.",
], [("E", FINE, None, None, [0, 1, 2, 3, 4])])

archive = "\n".join(
    f"Series {i:03d}. {plane} view saved to the archive. Both the annotated image and the original are available for comparison."
    for i in range(1, 61) for plane in ["Radial" if i % 2 else "Antiradial"]
)
add("LE05", "en", "separated-appendix", [
    "Supplement to the final ultrasound report",
    "Right breast mass G is 23 × 17 × 12 mm.",
    "Image index", archive, "End of index",
    "Impression",
    "Core needle biopsy of mass G is recommended.",
    "Booking appendix",
    "For core needle biopsy of mass G: episode EpisodeOfCare/lvg; deadline 2027-09-10T15:45:00+09:00.",
], [("G", CORE, "EpisodeOfCare/lvg", "2027-09-10T15:45:00+09:00", [1, 6, 8])])

add("LE06", "ko", "paired-different-methods", [
    "양측 유방 초음파 최종 소견",
    "좌측 유방 종괴 사는 16 mm입니다.",
    "우측 유방 병변 아는 5 mm입니다.",
    "병변 아에 대한 세침 흡인을 권고합니다.",
    "종괴 사에 대한 중심부 바늘 생검을 권고합니다.",
    "종괴 사의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/lvsa; 기한 2027-09-13T10:25:00+09:00.",
    "병변 아의 세침 흡인 메타데이터: 에피소드 Encounter/lvaa; 기한 2027-09-14T09:35:00+09:00.",
], [("아", FINE, "Encounter/lvaa", "2027-09-14T09:35:00+09:00", [2, 3, 6]),
    ("사", CORE, "Encounter/lvsa", "2027-09-13T10:25:00+09:00", [1, 4, 5])])

add("LE07", "ko", "historical-sampling", [
    "유방 검사 결과 보고서",
    "과거력에 따르면 2023년에 좌측 유방 종괴의 중심부 바늘 생검을 시행하였습니다.",
    "이번 검사에서 새로 확인된 종괴는 없습니다.",
    "추가 생검을 권고하지 않습니다.",
], [])

add("LE08", "ko", "unspecified-member", [
    "좌측 유방에 크기가 비슷한 종괴가 두 개 있습니다.",
    "두 종괴 중 하나에 대한 생검을 권고합니다.",
    "어느 종괴인지 명시되지 않았으며 예약 정보도 없습니다.",
], [(None, BIOPSY, None, None, [0, 1, 2])])

add("LE09", "ko", "discrete-visit", [
    "이전 검사에서는 우측 유방에 이상 소견이 없었습니다.",
    "이번 검사에서 우측 유방 병변 자는 12 mm로 측정되었습니다.",
    "판독 결론",
    "병변 자에 대한 생검을 권고합니다.",
    "병변 자의 생검 메타데이터: 에피소드 EpisodeOfCare/lvja; 기한 2027-09-15T14:20:00+09:00.",
], [("자", BIOPSY, "EpisodeOfCare/lvja", "2027-09-15T14:20:00+09:00", [1, 3, 4])])

add("LE10", "ko", "contralateral-comparison", [
    "비교 소견",
    "좌측 유방 병변 차는 기존과 같은 8 mm입니다.",
    "우측 유방 종괴 카는 19 mm입니다.",
    "병변 차에 대한 생검을 권고하지 않습니다.",
    "종괴 카에 대한 중심부 바늘 생검을 권고합니다.",
    "예약 내역",
    "종괴 카의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/lvka; 기한 2027-09-16T15:10:00+09:00.",
], [("카", CORE, "Encounter/lvka", "2027-09-16T15:10:00+09:00", [2, 4, 6])])


def write(name: str, content: dict) -> None:
    data = json.dumps(content, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with (HERE / name).open("x", encoding="utf-8") as out:
        out.write(data)


def freeze() -> None:
    docs, rows = [], []
    for c in cases:
        d = c["documents"][0]
        p = revision(c).patient
        items, evidence = [], {}
        for a in c["reference_instances"]:
            items.append(item(c, a["id"], a["label"], a["episode"], a["action"], a["deadline"]))
            evidence[a["id"]] = [dict(document_id=c["id"], **e) for e in a["evidence"]]
        ref = dict(id=c["id"], patient_group=c["patient"], language=c["language"], instances=items)
        docs.append(dict(id=c["id"], site="lv-"+c["split"], source=p.namespace, patient=p.local_id,
                         document_group=d["local_id"], version=d["version"], text=d["text"],
                         sha256=hashlib.sha256(d["text"].encode()).hexdigest(),
                         language=c["language"], completeness="complete"))
        slots = [dict(reviewer_id=f"simulated-slot-{n}", origin="synthetic_engineering",
                      reference_sha256=digest(ref), independent=True) for n in (1, 2)]
        resolution = dict(state="resolved_synthetic", reviewer_id="simulated-resolution",
                          reference_sha256=digest(ref), rationale=(
                              "One synthetic engineering author. Reviewer slots and resolution are simulated. "
                              "Explicit recommendations count even when target or episode remains unresolved."))
        rows.append(dict(id=c["id"], partition=c["split"], patient_group=c["patient"],
                         template_family=c["template_family"], document_ids=[c["id"]],
                         reference=ref, evidence=evidence, annotations=slots, adjudication=resolution))
    packet = dict(schema_version=1, synthetic_only=True, dataset_id="loop-verification-20261215",
                  version="1", purpose="sealed_simulation", partition_axes=["patient", "document", "site", "template"],
                  governance=dict(human_qualification="pending", study_authorization="pending",
                                  clinical_use_authorized=False), documents=docs, cases=rows)
    manifest = freeze_reference(packet)
    write("development.json", dict(schema_version=1, synthetic_only=True,
                                   cases=[c for c in cases if c["split"] == "development"]))
    inputs = [{k: v for k, v in c.items() if k != "reference_instances"}
              for c in cases if c["split"] == "evaluation"]
    write("evaluation-input-sealed.json", dict(schema_version=1, synthetic_only=True, cases=inputs))
    write("frozen-reference-sealed.json", packet)
    write("frozen-manifest.json", manifest)
    files = ["development.json", "evaluation-input-sealed.json", "frozen-reference-sealed.json",
             "frozen-manifest.json", "references.py", "author_packet.py", "check_reference.py"]
    receipt = dict(schema_version=1, baseline="621499b3226fda5af3885f9399a9d499460fd85b",
                   canonical_packet_sha256=digest(packet), canonical_manifest_sha256=digest(manifest),
                   counts=checks(), file_sha256={n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in files},
                   origin="Single synthetic engineering author. T13 reviewer slots and resolution are simulated.",
                   prior_adaptive_generator_inspected=True, external_annotation=False,
                   genuine_sealing_established=False, clinical_use_authorized=False,
                   inference_executed=False, model_outputs_read=False, network_calls=0)
    write("freeze-receipt.json", receipt)


if __name__ == "__main__":
    freeze()
