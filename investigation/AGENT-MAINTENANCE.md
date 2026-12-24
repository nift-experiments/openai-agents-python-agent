# Agent maintenance experience — round two

_Round-two historical table retained for provenance; it is not the final certification task suite (see below)._

Controlled tasks were executed by opencode / deepseek-v4.1-flash in one session using repository scripts on the same Linode host. Each task edited pinned source/template/asset, ran the complete `scripts/build.py` pipeline and verified marker/route persistence and restoration. Raw data: `evidence/benchmarks/nift-v420.json`, `evidence/benchmarks/round2-suite.json`.

| Maintenance task | Complete feedback time | Validation | Rebuilt pages |
|---|---:|---|---:|
| Add paragraph to authored English guide | 0.84 s (3-run median) | Marker in published page; restored | 1 |
| Edit one translation | 0.83 s (3-run median) | Marker in locale page only; restored | 1 |
| Change navigation label | 1.08 s | Marker in sidebar; restored | 294 |
| Change shared template | 1.97 s | Marker in output; restored | 1,173 |
| Change shared CSS | 2.06 s | Asset version changed; restored | 1,173 |
| Change API docstring | 3.92 s (3-run median) | Marker in API page; restored | 16 |
| Change public signature/type | 3.90 s (3-run median) | New signature in API page; restored | 16 |
| Add public API then remove | 3.87 s | Route delta 0; restored clean=verified | 4 |
| Interrupted build recovery | repair 1.57 s + 0.27 s | Marker verified; `nift build --repair` | — |

Observations:
- Ordinary docs/translation edits touch one authored source file; API edits touch one SDK source file; navigation/template/CSS are single shared files. No generated markdown copy needs manual editing.
- `scripts/dev.py` starts in 0.77 s and delivers edited content in 1.11 s median via full-page live reload (not HMR) in this environment; production `build.py` flows are shown above.
- `scripts/verify.py` is the single validation gate (~8 s) covering routes, metadata, headings, links/anchors, API, search and exports; browser/axe/Lighthouse evidence is retained separately.
- Limitations: one model/session, single controlled edit per task, artificial markers, no token accounting/human trial. Public API additions can widen affected pages via re-exports/inherited members/cross-reference indexes.


## Certification task suite (2026-12-24)

- Scripted 10-task maintenance suite in isolated copies: `scripts/agent_tasks.py`; results `evidence/certification/agent-tasks.json`.
- Tasks: guide correction/expansion, documented SDK example, translation update, SDK signature+docs, public API addition, navigation refactor, cross-reference resolution, accessibility/presentation fix, coordinated multi-file change, interrupted-build recovery.
- Result: passed=True; median tooling wait 10.64 s; per-task build/verify logs retained.
- Limitation: scripted tooling measurement, not a live external-model cohort; no token-accounting or model-variance claim.
