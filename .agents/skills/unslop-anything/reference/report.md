# The report

> **Studio Market-Calibrated Grading Overlay (Governs All Studio Verdicts):**
> - **Absolute `0–10` Commercial Calibration (`scripts/grading_rubric.py`):** Map `/24` totals onto the studio `0–10` scale anchored to **Linear / Stripe / Apple `10.0/10`** (`scripts/grading_rubric.py evaluate <grade.json>`).
> - **Hard Defect Caps (Never Averaged Away):**
>   - If `Task path = 0` (`broken_core_user_flow`), `Access = 0` (`a11y_blocker_wcag_fail`), or any score is an unverified `~` code-only estimate (`unverified_render`), the overall score is **hard-capped at `<= 2.9/10`** — NEVER `"20/24 Outpatient"`.
>   - If `Specificity <= 1` (`generic_ai_slop_template`) or `States and input <= 1` (`missing_error_empty_loading_states`), the overall score is **hard-capped at `<= 4.9/10`**.
> - **`< 5.0/10 DISCARD` & Decoupled Follow-Up Deltas:** Any absolute score `< 5.0/10` triggers mandatory **`DISCARD`** + `$deep-research` redesign instead of patching forward. Follow-up deltas (`Task path 2 -> 3`) are logged strictly as `delta_vs_previous` metadata and NEVER inflate the absolute market grade.

## Severity

- **Critical:** a user can't finish a task, gets wrong information, or can't read or reach a primary control.
- **Noticeable:** a task is slower or more confusing, or the screen clearly looks generated.
- **Minor:** polish that doesn't affect the task.
- **Ask first:** a fix that would change navigation, visual identity, monetization, or a frequently used control.

Keep Minor short. A long tail of polish buries the findings that matter. If there are more than eight, list the top eight and give a count for the rest.

## Scores

Score each dimension 0 to 4 from what you saw. A score needs a reason: the worst finding in that dimension, or what earned the 4.

| Dimension | Asks | 0 | 4 |
|---|---|---|---|
| Task path | Can people do what they came to do, fast, with controls where they expect them and nothing in the way? | Core task blocked or interrupted | Core task direct, thumb reachable, uninterrupted |
| Truth | Do labels, numbers, and states say what is true? | Errors shown as empty, invented data | Every number and state is real and labeled |
| Native fit | Navigation, gestures, controls, and safe areas as the platform expects. On the web: real buttons and links, URLs and back that work, focus, zoom, and native form controls | A website in a phone, or a web page that breaks the web | A fluent user trusts every screen |
| States and input | Loading, empty, error, offline, pressed, keyboard | Happy path only | Every state designed and reachable |
| Access | Targets, contrast, text scaling, screen reader labels and order | Unusable with a screen reader or large text | Labeled, ordered, scales cleanly |
| Specificity | Does it look like this product, not a template, old or new? | Could be any app; generated tells throughout | Built from this product's content and voice |

Total out of 24 (diagnostic sub-score mapped to studio `0.0–10.0` grading via `scripts/grading_rubric.py evaluate <grade.json> --require-cross-family` — **never** a standalone ship verdict; any `Task path = 0`, `Access = 0`, or unverified `~` estimate hard-caps the deliverable at `<= 2.9/10 DISCARD`):

- **21 to 24 (Diagnostic High — Candidate for Commercial Grading):** Eligible for `8.5–10.0/10` ONLY with verified browser/device evidence and zero hard-cap defects; ship ONLY if `scripts/grading_rubric.py` emits `ACCEPT` (`final_score >= pass_threshold`).
- **16 to 20 (Diagnostic Moderate — Iterate):** Maps to `6.0–8.4/10` (`ITERATE`); fix all Noticeable findings and list concrete `gaps_to_10`.
- **12 to 15 (Diagnostic Viable Floor — Heavy Iterate):** Maps to `5.0–5.9/10` (`ITERATE`); major structural and specificity work required before re-grading.
- **0 to 11 (Below Commercial Viability — Discard):** Maps to `< 5.0/10` (**`DISCARD`** + `$deep-research` redesign; do NOT patch forward).

Performance is not scored. It gets its own line (see [performance.md](performance.md)).

When you reviewed from code only, mark Native fit, States and input, and Access as estimated with a `~` before the score.

## Format

```text
Dr. Unslopovich's diagnosis
Verdict: <one dry sentence>
Stack: <stack and platforms>
Reviewed: <screens, top tasks, and whether from a running app or code only>
Score: <total>/24 <band>  Task path <n> · Truth <n> · Native fit <n> · States <n> · Access <n> · Specificity <n>
Performance: <"Not profiled." and the static leads, or what was profiled, how, and the numbers>

Critical
- <file:line> <what is wrong and who it hurts> -> <specific fix>

Noticeable
- <file:line> <what is wrong> -> <specific fix>

Minor
- <file:line> <what is wrong> -> <specific fix>

Ask first
- <file:line> <what is wrong> -> <proposed fix and what it would change for users>

Waived
- <rule or tell> kept because <reason>, recorded in the chart

Worth keeping
- <what already works and should survive the treatment>

Not checked
- <anything you could not verify, always including performance unless profiled>
```

Leave out empty sections, except Not checked.

If the screen is healthy, the verdict says so and the report is short. A report that invents problems to fill its sections is its own kind of slop.

## The verdict line

One sentence, dry, specific to this app. It names the worst thing, not the funniest. It is never cruel about the person and never about AI use; the patient is the screen.

Good: "The order button moved, the list stutters, and the dashboard reports numbers no one measured."

Bad: "Classic AI slop." It is generic, which is the thing we are treating.

## After a treatment

List what changed by screen. Capture before and after screenshots of the same screen, same data, same device, same appearance, when you can. Then run the self-check in [treatment.md](treatment.md) and give the new score.

## Saving the visit

Write the report to `.unslop-anything/visits/<YYYY-MM-DD-HHmm>-<scope>.md`, with the local time in 24-hour form and the scope as a short slug of the screens ("home", "checkout-flow"). If that file already exists, add `-2`, `-3`, and so on before `.md`; never overwrite a visit. File names sort by time, so `follow-up` reads the last file for the same scope in name order and adds a line per dimension: `Task path 2 -> 3`. Skip saving if `.unslop-anything/chart.md` says `visits: off`.
