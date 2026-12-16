# T11 synthetic examples

These are mocked model-contract examples, not model inference or patient cases.

| Reference | Original source | Legacy category output | T11 review-only result |
|---|---|---|---|
| M01 | Recommend pelvic MRI. Recommend chest CT. | One imaging candidate | MRI at [0,20), CT at [22,40); two IDs/flags/silent records/graph/worklist rows |
| M02 | Left lesion: Recommend MRI. Right lesion: Recommend MRI. | One ambiguous imaging candidate | MRI at [13,26), MRI at [42,55); two IDs, unknown target membership |
| Exact replay | Recommend pelvic MRI. | Category candidate | Duplicate exact span/action becomes one instance; cache replay does not republish |
| M03 | M01 plus an already tracked typed MRI task | Category/rule may suppress both | Only that exact MRI instance suppressed; CT remains; category/rule alone suppresses neither |
| Assertion | If clinically indicated, Recommend MRI. | Not used as a comparator | No new task; abstention and incomplete verification; no clean cache |
| Unrelated action | Recommend CT and review MRI. | Not used as a comparator | Whole-quote MRI acquisition claim abstains; independent human review needed |

All surviving tasks have unknown target cardinality, unresolved episode/deadline and no closure authorization. Recommendations are not imaging results or completed care.
