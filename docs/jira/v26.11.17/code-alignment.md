# code-alignment — autotel v26.11.17

Standing: PASS

## Identity
- Path: `/Users/sac/autotel`
- Branch at generation: main
- HEAD: e1659aab8324737414d86f47e26b9b5606a2b1dd
- Tracked files: 2607
- Tracked docs markdown: 80

## Build manifests (tracked at the commit above)
- `pyproject.toml`
- `Makefile`
- `Justfile`
- `README.md`

## Top-level layout (tracked file counts)
- `.`: 22
- `autotel`: 2290
- `bpmn`: 26
- `bpmn_only`: 1
- `docs`: 83
- `examples`: 21
- `jira`: 28
- `ontologies`: 4
- `receipts`: 4
- `schemas`: 5
- `scripts`: 6
- `templates`: 2
- `tests`: 115

## Prior doc waves
- `docs/jira/v26.9.19`
- `docs/jira/v26.11.16`

## Falsifiers
- Any tracked path above absent at HEAD, or a count differing from `git ls-files`.
- HEAD sha not equal to or an ancestor of the live HEAD.

## Acceptance
```bash
python3 ~/zcode-cli/scripts/docs_v261117.py validate /Users/sac/autotel
```
Expected: exit 0 and `PASS`.

## See Also
- `~/zcode-cli/scripts/docs_v261117.py`
