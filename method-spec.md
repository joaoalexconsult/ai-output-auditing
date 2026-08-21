# Method specification — steady-state block extraction

**Status: binding.** Any tool computing this series must implement M1–M6 exactly, or the series is not comparable across sessions.

---

## Why this document exists

A longitudinal series tracked heart rate during a fixed 60-minute steady-state block at a constant target power (~206 W), recorded at 1 Hz in `.fit` files.

An independent tool was pointed at one archived file and asked to reproduce the published row. It returned **205.44 W / 86.17 rpm** where the ledger held **206.15 W / 86.42 rpm**.

**Both were arithmetically correct.** The entire difference came from two undocumented choices:

1. **Where the main block starts and ends.** The file contains a warm-up ramp, the block, and a cool-down. Nobody had written down which samples counted.
2. **Whether a mid-block dropout is excluded**, and if so, whether that means the zero-power samples only or the whole ramp-down-to-zero-and-back envelope.

Neither tool was wrong. The *specification* was missing — and a successor computing it a third way would have silently broken a six-month series while producing entirely plausible numbers.

**The general lesson: numbers are not portable. Methods are.** Publishing a figure without the method that produced it is publishing a number that cannot be checked.

---

## M1 — Main-block window (power-defined, not lap-defined)

Lap markers in the source files run ~45 s offset from the actual block and are not used.

> **Window = the FIRST sample with `power >= 200` through the LAST sample with `power >= 200`, inclusive.** No smoothing, no rolling mean, no trimming.

The threshold is 200 W rather than 205 W because the ERG ramp crosses 200 W one to three samples before settling at target; using 205 W shifts the start by up to 3 samples and moves the result by ~0.01 bpm. The span is typically 3601–3602 samples, **not** a fixed 3600 — do not force a 3600-sample window.

## ⚠️ M1 GUARD — mandatory, added after two silent failures

M1 selects a window by a single threshold crossing and **does not validate what it returns.** It failed twice in two days, in opposite directions, and both times produced a plausible wrong answer rather than an error:

| Failure | What happened | What it returned |
|---|---|---|
| **Intensity below threshold** | Session run at 94% intensity, so power sat at ~194 W and never crossed 200 W. The selector caught only brief overshoots. | A **98-sample** window instead of ~3600 — with a believable-looking average that would have entered the series as a 60-minute figure. |
| **Leading spike** | A stray start-up spike (209 W at index 5, *before* the warm-up ramp began) anchored the window there. | **4074 samples** — the entire warm-up swept into the "main block", yielding a coherent, wrong 67.95-minute row. |

**Before publishing any row, check all three:**

1. **Window length ≈ 3600 samples (59–61 min).** 98 or 4074 means the selector misfired.
2. **Realised block power ≈ target.** If it is not, M1 does not apply and the row is not comparable to the series.
3. **Window start sits AFTER the warm-up ramp** — i.e. after the last sustained sub-threshold run, not at the first stray sample above it.

If any check fails, find the boundaries by hand **and say so in the row.** Never publish a window that failed a guard.

> **Generalisable rule: a method that selects a window by threshold must validate the window it returns.** A selector with no post-condition does not fail loudly; it returns something plausible.

*(A third case showed the guard working as intended: a window came back at 3695 samples — a fail — and investigation showed a genuine 60-minute block containing a 96-sample mid-session stoppage. 3695 − 96 = 3599. Not a misfire. The guard flagged, investigation resolved, the row stood.)*

## M2 — Intra-block anomaly exclusion (applies to mean power and cadence ONLY)

Inside the M1 window, find every **maximal contiguous run** of samples with `power < 205`. A run begins at the first sub-205 sample following a sample ≥205 (or the window's first sample) and ends at the last sub-205 sample before the next ≥205 (or the window's last). Treat missing power as 0.

A run qualifies as a **dropout envelope** — and is excluded **entirely**, ramp-down, zero floor and ramp-up alike — **if and only if both** hold:

- **(a)** run length ≥ 3 samples, **AND**
- **(b)** at least one sample in the run has `power == 0`.

A run that never touches 0 W is **not** excluded, whatever its depth or length. Nothing else is excluded, ever.

**Worked example.** One file's window contained three sub-205 runs:
- `481–483` — 3 samples at 200/202/204 W. The ERG ramp at the leading edge. Length passes, but minimum is 200 ≠ 0, so **(b)** fails → **not excluded.**
- `1829–1844` — 16 samples: `170, 102, 102, 33, 0×7, 7, 26, 57, 57, 168`. Both conditions pass → **excluded in full.**
- `3616–3618` — 3 samples flat at 137 W. Minimum ≠ 0 → **not excluded.**

Total dropped: 16 of 3602 → **206.15 W / 86.42 rpm.**
Excluding nothing gives 205.43 W. Excluding only the seven true zero samples gives 205.83 W. **Only the envelope rule reproduces the published figure** — which is exactly the ambiguity that made this document necessary.

## M3 — Exclusion does not propagate

`first-10-min`, `third-minus-first`, `last-20-min`, `decoupling`, `max` and the zone counts are computed on the **full** M1 window with **no** samples removed. Recomputing decoupling on the M2-cleaned set gives a different number, and it is not the published one.

## M4 — Thirds and windows

Thirds = the M1 window split into three consecutive parts of `floor(n/3)` samples, remainder appended to the third. `third-minus-first` = mean of the third third minus mean of the first (positive = rising). `first-10-min` = mean of the first 600 samples. `last-20-min` = mean of the final 1200.

## M5 — Decoupling: exact formula and sign

Split the window at `floor(n/2)`. Then:

```
ratio(H) = mean(power over H) / mean(HR over H)     # ratio OF THE MEANS
decoupling % = (ratio(H2) − ratio(H1)) / ratio(H1) × 100
```

**Sign convention: NEGATIVE = HR rising relative to power** (drift in the fatigue direction). This is the **opposite** sign to the common aerobic-decoupling convention, which reports first-over-second as a positive drift figure.

An independent tool using thirds-based ratios reported **+3.4%** where this spec reports **−1.94%** for the same file. Both describe the same physiology. Do not flip the sign and do not switch to thirds — the whole series is halves-based, ratio-of-means, negative-is-drift.

## M6 — Column definitions and the leading-zero amendment

`start_hr` = the first **valid** HR sample of the file, where valid = non-null **and** non-zero.

> **Amendment.** The original wording was "the first recorded HR sample", which on a strap that has not yet acquired returns a literal `0` — physiologically meaningless and not comparable. The rule is now: skip leading null/zero samples, take the first after them, and **record how many were skipped** so the choice stays auditable.
>
> This amendment changed **no** published row. Verified by re-reading every archived file: all but two carried a valid HR at index 0, so both rules coincided. The two affected rows are named in the ledger. **An amendment that silently changes history is a different and worse thing than one that does not — so the check was run before the wording changed, not after.**

`warmup_end` = mean HR over the 120 samples immediately preceding the M1 window, i.e. indices `[a−120, a−1]`. No power condition is applied; the expected ~192 W is a **check** on the window, not a selector — report the realised mean power alongside it.

⚠️ **Read `start_hr` and `warmup_end` together.** A low `start_hr` means that session's `warmup_end` is depressed by cold-start suppression and cannot be read as a baseline result.

---

## Timezone

Slot is recorded as the file's start timestamp, **UTC-tagged**. Local time is UTC+1 during the period covered. Convert explicitly; do not read the UTC figure as wall-clock. *(Confirmed against the device: it writes true UTC per the FIT specification rather than stamping local time into the UTC field.)*
