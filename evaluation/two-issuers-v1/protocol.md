Disclosure (added after review): the answer parser was extended in commit
`e44c35a`, after these questions were frozen in `7e0256b`, to accept their
exact unit-prefix phrasings. This check confirms values, units and citations
for these six questions only; it is not a held-out parsing result. A separate
held-out paraphrase set is in `../two-issuers-paraphrase-v1/`.

T1–T4 and M1 were independently written by a separate Codex reviewer before any
evaluation outputs. The implementation author added M2 to exercise the same display
conversion on the other issuer, and derived expected numbers separately. There was
no human adjudication. Both SQL-free answer paths use the project's supported
historical lookup/change model. For T4 the model may safely return unresolved:
the numeric fact table alone cannot establish an amendment's scope. Evaluate
the amendment note separately against the original filing accession.

Check expressed units, exact normalized values and signed change, percent
recomputation, every cited evidence ID/period/accession/source URL and page or HTML
locator, and an empty evidence/value/calculation payload on each unresolved case.
Record results by issuer. Pin both Tesla source documents and their actual
accessions. Use aggregate filing data only; no model or financial forecasts.
