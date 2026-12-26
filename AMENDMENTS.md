# Changes after the freeze
## Amendment 1, 2026-12-26, before any score was computed
**What was seen.** The filter "three judges cannot be read" removed 72 of 386 cases, 19%, against 7% in the exploration data. Most of these panels include a visiting judge, which became common in 2025; the reader expects three circuit judges. A few are odd PDF spacing. By ruling type, 54 are opinions and 18 are Rule 36 affirmances. No recording's score had been looked at.

**What changes.** Nothing in the registered test. It runs exactly as frozen, on the 261 cases left, and it alone decides pass or fail.

**What is added.** A second result with these 72 put back, reported next to the first. Their voices are named without a panel list, as in the forecast. The rival still gets whichever circuit judges appear in the panel line. A visiting judge has no voice print, so that judge's talk may be counted as counsel's. The code is in `step_extra` and `loose_panel`.

**Duplicate check.** The court's server gives no checksum for 132 of the 386 recordings, so the registered duplicate rule cannot see them. Finished timelines will also be compared, and any identical pair disclosed.
