# Paraphrase held-out check (two issuers), v1

## Why this set exists

The six `two-issuers-v1` questions were frozen in commit `7e0256b`. The answer
parser was then extended in commit `e44c35a` to accept their exact unit-prefix
phrasings ("In USD billions, ...", "By how many USD millions ..."). That check
therefore confirms values, units and citations for those six questions only; it
is not a held-out parsing result. This set is a held-out test of the parser as
it stood at `e44c35a` (unchanged through `main` at `b45977d`).

## How the questions were written

* Written after parser commit `e44c35a` and before the system was run on any
  of them. They are committed in their own commit, before any result exists.
* Author: the AI assistant (Claude) fixing the review findings. It did not open
  `src/finreport/answers.py` or probe the CLI with candidate wordings before
  freezing. It had seen the six `two-issuers-v1` questions and the review
  report, which quotes two failing probe phrasings; neither is reused here.
* Each question asks for a figure in a different wording from the frozen six:
  unit request at the end of the sentence or spelled out, "fiscal year 2024",
  "increase between", a second metric (net income), and a metric the Tesla
  snapshot does not contain.
* Expected values come only from the evidence already committed in
  `examples/tsla_fy2024/output/fact_table.json` and
  `examples/msft_fy2024/output/fact_table.json` (same filings, same accessions):
  Tesla revenue 97,690 / 96,773 USD millions; Microsoft revenue 245,122 / 211,915
  and net income 88,136 USD millions. P3's change is 245,122 - 211,915 = 33,207.
  P5 has no expected value: the Tesla snapshot holds revenue only, so the
  correct behavior is `unresolved` with no value, calculation or evidence.

## Scoring (fixed before the run, implemented in `run.py`)

A case passes only if all its checks hold:

* status equals the expected status (`answered` or `unresolved`);
* answered: accession equals the snapshot accession; cited evidence IDs and
  period labels equal the expected lists, in order; every citation's source
  URL, accession and checksum match the snapshot; the raw amount text appears
  in its excerpt; the normalized value (or signed absolute change) equals the
  expected decimal exactly;
* answered with a requested unit: the display string reads `USD <number> <unit>`
  in the requested unit and states the same amount exactly;
* unresolved: no value, no calculation, no evidence, and a reason code.

## Run and reporting rules

* Command: `python evaluation/two-issuers-paraphrase-v1/run.py > evaluation/two-issuers-paraphrase-v1/results.json`.
* The first run is committed as-is, whatever it shows, including unresolved
  and `unsupported_question` counts.
* The parser is not changed in response to these results. Any later parser
  change needs a new, separately frozen question set to be measured.
* No model, network or GPU access is used.
