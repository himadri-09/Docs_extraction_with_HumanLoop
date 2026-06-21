# AI Engineering Intern — Take-Home Assignment
**FinacPlus AI Team**

**Time budget:** 1–2 days of focused effort (work at your own pace; just note roughly how many hours you spent)
**Next step:** A live walkthrough (20-30 min) where we'll read your code together and ask you to run it on a document you haven't seen

---

## What you're given

Two sample mortgage documents in `fixtures/`:
- `loan_doc.pdf` — a Loan Estimate
- `appraisal_doc.pdf` — a Property Appraisal Summary

Both are modeled on real intake documents: messy, with a value corrected on a later page, at least one figure needing careful sign handling, and a degraded/noisy block somewhere in the scan. This is intentional — if you get a clean, fully confident result on the first try, look again.

---

## Part 1 — Extraction Pipeline (primary focus)

Build a pipeline — not a one-off script — that extracts structured JSON from both documents: loan/property identification, monetary figures, tabular data, and any degraded text blocks.

**Requirements:**
1. Every top-level field gets a `source_page` and a `confidence` (`high`/`medium`/`low`, with a one-line reason when not `high`).
2. Where a value on one page is corrected elsewhere in the document, your pipeline must resolve this using an explicit, statable rule — not a hardcoded assumption about which page wins.
3. Where totals or subtotals don't reconcile after applying a correction, decide and document whether you flag it, recompute it, or leave it as-stated. There's no single right answer; we want a deliberate choice.
4. Use the same extraction logic and output schema for both documents. If your core pipeline branches based on which document it's looking at, treat that as a smell.

**Tooling:** open source or commercial, your call — OCR, layout-aware parsing, vision-LLMs, classic rules, or a mix. Be ready to justify the tradeoffs (cost, latency, accuracy) for a pipeline that would run on real volume in production.

**Out of scope:** polished error handling, packaging, or 100% accuracy. An honest 80% with correct confidence flags beats a confident, wrong 100%.

---

## Part 2 — Operability Design (secondary focus)

This pipeline will be run daily by a non-technical mortgage ops analyst, not an engineer. When something is flagged low-confidence, they need to review it, correct it, and have that correction actually feed back into the system.

Write a short design doc covering:

1. **Human review tool.** Pick a real open-source tool (e.g. Label Studio or another, your choice) and describe how you'd self-host it locally for this use case. A working local instance with one of your low-confidence extractions loaded in — even just a screenshot — earns real credit; you don't need to wire it fully into your pipeline.
2. **CI/CD plan**, described in terms a non-technical stakeholder could sign off on: how a reviewer's correction flows back into the system, what gets automatically checked before any change ships, and what still requires a human approval before reaching production. We run Jenkins/Forgejo internally — feel free to sketch in those terms, but the reasoning matters more than the YAML.
3. **Your definition of "retraining."** This is your call to make and justify: it could mean updating a prompt/few-shot library from corrected examples, fine-tuning or active-learning a model, adjusting confidence thresholds from observed override rates, or something else. State what's being improved, why, and how often.
4. **A 4–6 sentence explanation for the non-technical operator** — no jargon, no architecture talk. If you can't compress it to that, the design is probably too complex for whoever has to run it day to day.

**Out of scope:** a fully wired, production-grade CI/CD system. A working local tool plus a clearly reasoned design doc is the bar.

---

## Submission

- A git repo (zip or link) with your pipeline code, a README on how to run it, and your design doc (markdown is fine)
- Note your actual time spent
- Come ready to run your code live and talk through your least-certain decisions — "I wasn't sure about X, here's what I'd do with more time" is a strong answer, not a weak one

## What the live walkthrough covers
1. You walk us through your design doc and key decisions
2. You run your pipeline live on both sample documents
3. A quick look at your local review-tool setup
4. Open debrief: what you'd change with another day, and what you'd fix first before this touched real production data
