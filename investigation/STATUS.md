# Migration status

Status: **certification campaign complete** (2026-12-24). Repository `openai-agents-python-agent` builds cleanly, verifies with 0 issues, and has final certification evidence under `evidence/certification/`.

- Final commit: recorded by campaign.
- Warm full median (10): 2.60 s / warm RSS 27.3 MiB; cold 9.56 s; no-change 0.49 s; guide edit 1.23 s; translation edit 1.17 s.
- Verification: 0 issues; routes 1,173; link occurrences 212,248 (local internal 175,027; missing targets 0, missing anchors 0).
- Semantics: see `investigation/CERTIFICATION.md`; Python object-level missing/extra symbols 0 and semantic differences 0 after documented normalization; TS page-level differences are reviewed/classified; residual anchor exceptions and presentation differences are disclosed in `KNOWN-DIVERGENCES.md`.
- Differential/recovery: True; agent task suite: True.
- Documentation and reports: README, CERTIFICATION.md, KNOWN-DIVERGENCES.md, CI-PILOT.md, MAINTENANCE-SECURITY.md, lab report.
- No OpenAI contact/issues/PRs. Temporary certification Linodes deleted.
