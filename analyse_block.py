#!/usr/bin/env python3
"""
Steady-state block extraction from a cycling .fit file, implementing method-spec.md.

The point of this script is not the arithmetic — it is that the arithmetic is
*specified*. Two competent tools once produced different headline numbers from the
same file purely because the block boundary and the dropout rule were never written
down. M1-M6 exist so that any implementation returns the same figures, and the M1
guard exists because the boundary selector failed silently, twice, in opposite
directions.

Usage:
    python analyse_block.py ride.fit
    python analyse_block.py ride.fit --target-power 206 --hr-band 134 140

Requires: fitdecode  (pip install fitdecode)
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field


# --------------------------------------------------------------------------- #
# M1 / M2 thresholds. These scale with the session's target power: see the
# guard note below on why a fixed 200 W threshold breaks at reduced intensity.
# --------------------------------------------------------------------------- #
WINDOW_ENTRY_FRACTION = 200 / 206   # M1: selector threshold, as a fraction of target
DROPOUT_FRACTION = 205 / 206        # M2: sub-threshold run boundary
GUARD_SPAN = (3540, 3660)           # M1 guard: acceptable window length, samples
GUARD_POWER_TOLERANCE = 4.0         # M1 guard: acceptable |realised - target| in W


@dataclass
class Record:
    hr: int | None
    power: float
    cadence: float | None


@dataclass
class GuardResult:
    span_ok: bool
    power_ok: bool
    start_after_ramp: bool
    notes: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.span_ok and self.power_ok and self.start_after_ramp


def load(path: str) -> list[Record]:
    """Read 1 Hz records. Missing power is treated as 0 per M2."""
    try:
        import fitdecode
    except ImportError:
        sys.exit("fitdecode is required:  pip install fitdecode")

    out: list[Record] = []
    with fitdecode.FitReader(path) as fit:
        for frame in fit:
            if frame.frame_type == fitdecode.FIT_FRAME_DATA and frame.name == "record":
                f = {fl.name: fl.value for fl in frame.fields}
                out.append(
                    Record(
                        hr=f.get("heart_rate"),
                        power=f.get("power") or 0,
                        cadence=f.get("cadence"),
                    )
                )
    if not out:
        sys.exit("No 1 Hz records found in that file.")
    return out


def sub_threshold_runs(recs: list[Record], lo: int, hi: int, threshold: float) -> list[list[int]]:
    """Maximal contiguous runs of samples below `threshold`, within [lo, hi]."""
    runs, current = [], []
    for i in range(lo, hi + 1):
        if recs[i].power < threshold:
            current.append(i)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return runs


def find_window(recs: list[Record], target_power: float) -> tuple[int, int, GuardResult]:
    """
    M1: window = first through last sample at or above the entry threshold.

    Then the M1 GUARD, which exists because M1 alone returns a plausible wrong
    answer rather than an error. Both observed failures are handled:

      * intensity below threshold  -> selector catches only overshoots, returns
                                      a ~98-sample window that looks like a result
      * stray leading spike        -> window anchors before the warm-up ramp and
                                      sweeps it into the block

    The leading-spike case is corrected here by walking past any long
    sub-threshold run at the head of the naive window: the block starts after the
    warm-up, not at the first stray sample above it.
    """
    entry = target_power * WINDOW_ENTRY_FRACTION
    above = [i for i, r in enumerate(recs) if r.power >= entry]
    if not above:
        sys.exit(
            f"No samples at or above {entry:.0f} W. If this session ran at reduced "
            f"intensity, pass the actual target with --target-power; M1 does not "
            f"apply across different target powers and the row is not comparable."
        )

    naive_start, end = above[0], above[-1]

    # Walk past a leading warm-up ramp that a stray spike anchored us before.
    dropout_threshold = target_power * DROPOUT_FRACTION
    head_runs = [
        r for r in sub_threshold_runs(recs, naive_start, end, dropout_threshold)
        if r[0] <= naive_start + 60 and len(r) >= 60
    ]
    start = head_runs[-1][-1] + 1 if head_runs else naive_start

    span = end - start + 1

    # A session ridden BELOW the target never sustains the entry threshold: only
    # scattered samples cross it, so the leading sub-threshold run can extend past
    # the last qualifying sample and push `start` beyond `end`. That is not a
    # window, and dividing by its length used to raise ZeroDivisionError instead
    # of saying so. Reduced-intensity rides are a legitimate input -- the answer
    # is "M1 does not apply", not a stack trace.
    if span <= 0:
        qualifying = sum(1 for r in recs if r.power >= entry)
        mean_power = sum(r.power for r in recs) / len(recs) if recs else 0.0
        sys.exit(
            f"M1 found no usable window: only {qualifying} of {len(recs)} samples "
            f"reach {entry:.0f} W, and they are scattered rather than sustained "
            f"(mean power {mean_power:.1f} W against a {target_power:.0f} W target). "
            f"Skipping the leading ramp moved the start past the last qualifying "
            f"sample.\n"
            f"This is what a deliberately reduced-intensity ride looks like. M1 does "
            f"not apply and the session is NOT comparable to the series. Re-run with "
            f"--target-power set to the intensity actually ridden if you want the "
            f"block statistics; do not publish the result as a Table 4 row."
        )

    realised = sum(recs[i].power for i in range(start, end + 1)) / span

    guard = GuardResult(
        span_ok=GUARD_SPAN[0] <= span <= GUARD_SPAN[1],
        power_ok=abs(realised - target_power) < GUARD_POWER_TOLERANCE,
        start_after_ramp=(start != naive_start) or not head_runs,
    )
    if start != naive_start:
        guard.notes.append(
            f"M1 misfired on a leading spike: naive start {naive_start}, "
            f"corrected to {start} after a {start - naive_start}-sample warm-up ramp."
        )
    if not guard.span_ok:
        guard.notes.append(
            f"SPAN FAIL: {span} samples, expected {GUARD_SPAN[0]}-{GUARD_SPAN[1]}. "
            f"Investigate by hand before publishing. A genuine block containing a "
            f"mid-session stoppage will overshoot by roughly the length of the stop."
        )
    if not guard.power_ok:
        guard.notes.append(
            f"POWER FAIL: realised {realised:.2f} W vs target {target_power:.0f} W. "
            f"M1 does not apply; this row is not comparable to the series."
        )
    return start, end, guard


def analyse(recs: list[Record], target_power: float, hr_band: tuple[int, int]) -> None:
    start, end, guard = find_window(recs, target_power)
    window = list(range(start, end + 1))
    dropout_threshold = target_power * DROPOUT_FRACTION

    # M2: exclude qualifying dropout envelopes -- power and cadence only.
    excluded: set[int] = set()
    for run in sub_threshold_runs(recs, start, end, dropout_threshold):
        qualifies = len(run) >= 3 and min(recs[i].power for i in run) == 0
        if qualifies:
            excluded.update(run)
            print(
                f"  M2 excluded envelope: samples {run[0]}-{run[-1]} "
                f"({len(run)}s, floor {min(recs[i].power for i in run):.0f} W)"
            )
        elif len(run) >= 3:
            print(
                f"  M2 kept run: samples {run[0]}-{run[-1]} ({len(run)}s, "
                f"floor {min(recs[i].power for i in run):.0f} W) -- never reaches 0 W"
            )

    clean = [i for i in window if i not in excluded]
    hr_all = [recs[i].hr for i in window if recs[i].hr]
    hr_clean = [recs[i].hr for i in clean if recs[i].hr]
    power = [recs[i].power for i in clean]
    cadence = [recs[i].cadence for i in clean if recs[i].cadence is not None]

    print(f"\nM1 window: {start}-{end}  ({len(window)} samples, {len(window)/60:.2f} min)")
    print("M1 guard: " + ("PASS" if guard.passed else "FAIL"))
    for note in guard.notes:
        print(f"  ! {note}")

    # M6: first valid HR, skipping leading nulls/zeros, and report how many.
    skipped = 0
    for r in recs:
        if r.hr:
            break
        skipped += 1
    print(f"\nstart_hr        {recs[skipped].hr}   (skipped {skipped} leading null/zero samples)")

    if start >= 120:
        wu = range(start - 120, start)
        wu_hr = [recs[i].hr for i in wu if recs[i].hr]
        wu_pw = sum(recs[i].power for i in wu) / 120
        print(f"warmup_end      {sum(wu_hr)/len(wu_hr):.2f} @ {wu_pw:.1f} W")

    # M2 cells
    print(f"\nmain_hr         {sum(hr_clean)/len(hr_clean):.2f}      (M2-clean)")
    print(f"power           {sum(power)/len(power):.2f} W")
    if cadence:
        print(f"cadence         {sum(cadence)/len(cadence):.2f}")
    print(f"                dropped {len(excluded)} of {len(window)} samples")

    # M3: computed on the FULL window -- exclusion does not propagate.
    n = len(hr_all)
    third = n // 3
    t1 = sum(hr_all[:third]) / third
    t3 = sum(hr_all[2 * third:]) / len(hr_all[2 * third:])
    print(f"\n-- M3: below computed on the FULL window, no exclusions --")
    print(f"thirds          {t1:.2f} / {sum(hr_all[third:2*third])/third:.2f} / {t3:.2f}")
    print(f"third-first     {t3 - t1:+.2f}")
    print(f"first_10min     {sum(hr_all[:600])/600:.2f}")
    print(f"last_20min      {sum(hr_all[-1200:])/1200:.2f}")
    print(f"max_hr          {max(hr_all)}")

    # M5: halves, ratio of means, negative = drift.
    half = n // 2
    pw_all = [recs[i].power for i in window]
    r1 = (sum(pw_all[:half]) / half) / (sum(hr_all[:half]) / half)
    r2 = (sum(pw_all[half:]) / len(pw_all[half:])) / (sum(hr_all[half:]) / len(hr_all[half:]))
    print(f"decoupling      {(r2 - r1) / r1 * 100:+.2f}%   (negative = HR rising vs power)")

    lo, hi = hr_band
    print(f"\nin band {lo}-{hi}   {sum(1 for x in hr_all if lo <= x <= hi) / n * 100:.1f}%")
    print(f"above {hi}        {sum(1 for x in hr_all if x > hi)} samples")

    if not guard.passed:
        print("\n*** GUARD FAILED -- do not publish this row without investigating. ***")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fitfile")
    ap.add_argument("--target-power", type=float, default=206.0,
                    help="target block power in watts (default 206)")
    ap.add_argument("--hr-band", type=int, nargs=2, metavar=("LO", "HI"), default=(134, 140),
                    help="heart-rate band to report time in (default 134 140)")
    args = ap.parse_args()

    analyse(load(args.fitfile), args.target_power, tuple(args.hr_band))


if __name__ == "__main__":
    main()
