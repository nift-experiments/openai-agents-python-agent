# Migration status

Status: **editorial certification complete** (2026-12-24). Repository `openai-agents-python-agent` builds cleanly, verifies with 0 issues, and retains canonical evidence under `evidence/certification/`.

- Warm full median (10 runs): 2.52 s (upstream 261.61 s; 103.8× faster); cold 10.52 s; no-change 0.45 s; guide edit 1.26 s; translation 1.22 s. Standard magnitude medians are used (arithmetic mean of the two middle observations for n=10).
- Equivalent memory: process-tree RSS 45.4 vs 627.3 MiB upstream (13.8× lower); cgroup delta 27.4 vs 609.7 MiB (22.2× lower).
- Verification: 0 issues; 1,173 routes; 0 missing internal targets/anchors. Historical anchor exceptions: TS 44 IDs / Python 1 ID (see `KNOWN-DIVERGENCES.md`); internal broken anchors remain 0.
- Semantics: Python API 3,102 symbols, 0 missing/extra, 0 semantic signature/docstring differences within the documented method; TS API 1,026 identical / 224 presentation-only / 3 documented upstream differences at page level; TS authored 4 identical / 30 presentation-only / 1 intentional home adaptation / 0 unresolved content defects.
- Differential/recovery: 14/14 checks passed; scripted task suite: yes (concurrency/timing caveat in evidence).
- Reports: `README.md`, `investigation/CERTIFICATION.md`, `investigation/KNOWN-DIVERGENCES.md`, `investigation/CI-PILOT.md`, `investigation/MAINTENANCE-SECURITY.md`, lab report.
- No OpenAI contact/issues/PRs. Temporary Linodes deleted; receipt in `evidence/certification/cleanup.json`.
