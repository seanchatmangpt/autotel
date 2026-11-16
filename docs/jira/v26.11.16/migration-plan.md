# autotel migration plan v26.11.16

Standing: UNVERIFIED

## Identity
- Path: /Users/sac/autotel
- Remote: https://github.com/seanchatmangpt/autotel.git (origin/main)
- Branch: main@4f91fd8; last commit 2026-04-27; 99 commits; 125 MB
- Languages/build: Python (pyproject.toml), Justfile, Makefile
- Nested repos: autotel/spiff-example-cli — VENDOR clone of
  https://github.com/sartography/spiff-example-cli.git main@9876974 (31 MB, dirty 1,
  untracked 1, not a registered submodule: "no submodule mapping found")

## Observed state
- Dirty 19: autotel/engines/integrations/*_picosparql.py, autotel/factory/processors/*.py
  (bpmn/dmn/dspy/jinja/otel/owl), one deleted README under engines/seven_tick, pyproject.toml,
  Justfile, docs/, spiff-example-cli (nested dir), receipts
- Untracked 14: Justfile, docs/jira/, receipts/, tests/test_t013..t016_*.py,
  tests/test_cns_graph_binary.py
- Ahead 2 / behind 5 vs origin/main
- Stash: 0; unpushed branches: 0 (but main is ahead 2)
- Build dirs: none at top level; TESTS_RUN_OUTPUT.txt 1.1 MB
- Submodules: none registered (spiff-example-cli is an unregistered nested clone)

## What it is
Enterprise BPMN 2.0 orchestration framework combining DMN, DSPy, SHACL, OWL, Jinja2 and
OpenTelemetry into a unified processor architecture.

## Classification
DORMANT (census agrees; last commit 2026-04-27, but a real uncommitted processor WIP exists)

## Migration risk
HIGH. 2 unpushed commits on main, 19 modified files of processor/integration work, 5 new
integration tests, receipts/ untracked. Behind 5 means a merge is needed before push. Nested
vendor clone would be lost but is re-cloneable. No secrets observed.

## Recommended action
COMMIT-PUSH
1. `cd /Users/sac/autotel && git status --porcelain` — review the 19 dirty + 14 untracked.
2. DECISION: commit the processor/picosparql WIP as-is or on a `wip/processors-2026-04` branch.
3. `git checkout -b wip/migration-2026-11 && git add -A -- . ':!spiff-example-cli' && git commit`
4. `git push -u origin wip/migration-2026-11` (avoids resolving the behind-5 merge now).
5. DECISION: spiff-example-cli — drop it (`VENDOR-RECLONE` later) or add as a submodule.
6. Re-clone on new machine; do not copy the 125 MB directory.

## First commands on the new machine
`git clone https://github.com/seanchatmangpt/autotel.git && cd autotel && just test`
(or `pip install -e . && pytest` if Justfile recipe absent)

## See Also
- ../v26.9.19/
- /Users/sac/docs/jira/v26.11.16/README.md (master index)
