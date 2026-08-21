# Failure log — excerpts

Every model error caught, logged as **what happened / root cause / prevention**. Newest first. When the same failure recurs, it graduates into a hard rule in the project's instruction file.

These are excerpts from a longer running log, selected because they are methodological rather than personal. Domain specifics are generalised; the failures are verbatim in structure.

**The meta-pattern:** almost every entry is the same underlying error — **filling a gap with a plausible inference instead of verifying or asking.** The output is fluent, internally consistent, and wrong on the specifics. That combination is what makes it survive review.

---

### Two fabricated figures in a document, one contradicting a check run hours earlier

A CV drafted by the assistant claimed *"two **public** repositories"* — having verified that same morning, with `curl`, that both returned 404 unauthenticated and were therefore **private**. That verification had been used to decide it was safe to write sensitive notes elsewhere; the opposite was then asserted in a document intended for an employer. The same draft claimed *"~200 sessions analysed"* where the true count was **46**. The number was invented, not estimated.

**Root cause:** fluent drafting overrode verification. Prose written to sound substantiated *feels* substantiated, and figures introduced by the assistant itself were never re-checked. This is a worse failure in kind than reasoning badly from real data — it is assertion with nothing behind it.

**Caught by:** an external reviewer (a different model, asked for adversarial critique), not by the author.

**Prevention:** every number in a document that leaves the repository is **counted at the moment it is written, and the count is shown.** If a figure cannot be produced by a command, it does not go in.

---

### A gate built on a proxy that did not predict the thing it gated

A return-to-activity gate was set on measurement **X** reading below a threshold. But the activity loaded function **Y**, and X and Y are different functions of the same joint — one a precision grip, the other a wrapping grip, already cleared by separate evidence. **The gate measured the wrong thing.** It then survived a live disconfirmation: the activity was performed with no adverse response, and the gate was still being quoted the following day.

**Root cause:** a plausible-sounding proxy adopted as a criterion without stating the mechanism by which it predicts the risk.

**Prevention:** **before making X the gate for Y, state the mechanism by which X predicts Y and check it against what the activity actually loads.** A gate that cannot name its own mechanism is a guess wearing a threshold. Secondary: **evidence against a gate reopens it immediately**, not when someone asks.

---

### "Not documented" asserted after a search that used the wrong vocabulary

Asked about a topic, the assistant searched the reference document for symptom wording, found nothing, and reported that the file did not cover it. **The file covered it in full, in a section headed CRITICAL** — indexed by category rather than by symptom.

**Root cause:** general knowledge applied over the documented specific case, then a failed keyword search reported as the *file's* gap rather than the reader's.

**Prevention:** reference sections are searched **by section title, not by keyword.** A "not documented" conclusion requires having read the relevant section, not merely having grepped for a phrase. A **topic index** was added to the document mapping subjects to sections, precisely so search luck stops being load-bearing.

---

### A prediction read back as history — by its own author

The document holds forward-looking plans and historical records **in the same voice**. A plan written on day one — "tomorrow will be session A" — was, on day two, restated as a fact about what had happened. A second model then inherited the error from the file and repeated it. The error reached **four locations** before anyone checked the primary source.

**Root cause:** a prediction hardening into a record because nothing in the format distinguished them.

**Prevention:** anything describing an event that has already occurred is **checked against the primary log before it is written**; forward-looking lines are phrased as plans ("scheduled", "expected") so they cannot be misread as history. *The number of repetitions is the grain of the cost of not checking the first time.*

---

### Causality read off a printout too coarse to show it

An analysis correctly ran an artifact screen at 1 Hz as specified, then judged the **ordering** of two events from a 6-second-resolution printout generated for a different purpose. At 6 s the two events appear simultaneous and the ordering is invisible. The conclusion inverted when re-checked at 1 Hz: the variable assumed to be the cause was in fact the response.

**Root cause:** the standing rule covered *artifact detection* at full resolution but not *causal claims*, so the coarse view felt acceptable.

**Prevention:** **sub-sample any derived causal claim at full resolution, not only the artifact screen.** Ordering is invisible above ~5 s resolution.

---

### A summary statistic that would have prescribed the opposite intervention

A metric doubled between sessions and was read as accumulating fatigue; the indicated response was rest. Broken down **by position within the session**, 49.8% of the excess sat in a single early block — the profile of starting too hard and settling, not of fatiguing. The indicated response was instead "start steadier", which costs nothing.

The narrower intervention was applied and the metric fell **73%** the next session.

**Root cause:** a whole-session aggregate hiding a within-session structure that pointed the other way.

**Prevention:** **when a metric moves, find WHERE inside the session it moved before deciding what it means.** Same data, opposite interventions, and the summary would have been wrong.

---

### A file that was not the file it was claimed to be

An export was supplied as "today's session". It carried the **same opaque filename** as the previous day's export and hashed **identically** to the archived file from the day before. Had it been analysed, it would have produced the previous day's figures under today's date — correct duration, correct power, entirely plausible, and a corrupted row that nothing downstream would have flagged.

**Prevention:** **verify that an uploaded file is the session it is claimed to be before analysing it** — check the first-record timestamp against the reported date, or hash it against the archive. **Never trust the filename.** This matters more where the analyst cannot see the source system and only ever receives what is handed across.

---

### A document that looked perfect and was machine-unreadable

An HTML document was exported to PDF and rendered flawlessly to a human eye. Text extraction — how the receiving system would actually read it — returned a document with **no name, no headings, no job titles, no dates**: every glyph in a non-regular weight, and every digit, failed to encode. The embedded font's character map was broken by an OpenType feature and a variable-font instance.

**Root cause:** verifying the *appearance* of an artifact rather than the *interface it is consumed through.*

**Prevention:** open the PDF and search for a string you know is in it. **If your own name is not findable, the file is broken regardless of how it looks.** Five seconds, and it catches every variant of this including unanticipated ones.
