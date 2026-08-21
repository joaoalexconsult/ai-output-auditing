# AI Output Auditing: working artifacts

Since March 2025 I have used LLMs as working collaborators on one long-running project: a data-driven athletic training system, with version-controlled documentation and analysis of raw sensor files.

The project itself is private, because it contains medical and family detail. This repository holds the parts that can be published: **the method specifications, the failure log, and a runnable implementation.**

It exists because a claim like *"I audit AI output"* is impossible to check on a CV. These three files are the version you can check.

---

## What's here

| File | What it is |
|---|---|
| **[`method-spec.md`](method-spec.md)** | A binding specification for a repeated time-series measurement. It was written after two competent tools produced different headline numbers from the same file, purely because nobody had written down where the measurement window starts. It also carries the validity guard added after the specification failed silently, twice. |
| **[`failure-log.md`](failure-log.md)** | Excerpts from a running log of model errors caught, with root cause and prevention. Newest first. When a failure repeats, it becomes a hard rule. |
| **[`analyse_block.py`](analyse_block.py)** | A runnable implementation of the specification, including the guard. Works on any cycling `.fit` file. |

## What the work actually consists of

**1. Cross-model verification.** Running a second model over the first model's method, not its conclusion, to see whether they agree. The interesting result is never that they agreed. It is the case where two analyses are both arithmetically correct and still disagree, because a boundary was never defined. That case is what produced `method-spec.md`.

**2. Checking output against the source.** The failure that matters is output that is fluent, internally consistent, and wrong on the specifics, because that is the kind that survives review. Most entries in `failure-log.md` are that.

**3. Writing the failure down.** A log of caught errors is worth more than a log of successes, because the same failure comes back wearing different clothes. When it comes back often enough, it stops being a mistake and becomes a rule.

## What is deliberately not here

No personal, medical or family data. No raw session files. Nothing from the private repositories beyond the methodology above.

The sample values in `method-spec.md` are training figures, such as target power in watts and heart-rate zone boundaries. They are kept because the specification means nothing without them.

## Honest scope

I am not an engineer. I direct and audit models; I do not build them.

The Python here was written with AI assistance and reviewed by me. That is the same working relationship this repository documents, so hiding it would be strange. **The skill on offer is noticing when output is wrong, not producing it unaided.**

---

*João Alexandre · [linkedin.com/in/joaoalexconsult](https://www.linkedin.com/in/joaoalexconsult/)*
