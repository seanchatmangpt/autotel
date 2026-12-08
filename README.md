# autotel

`autotel` is a Python 3.11+ BPMN 2.0 orchestration framework with OpenTelemetry tracing built into every CLI
command. `pyproject.toml` names the distribution `autotel-prototype` (version 0.1.0) and describes it as an
"Enterprise BPMN 2.0 orchestration engine with zero-touch telemetry integration"; `autotel/__init__.py` carries a
near-variant docstring, "AutoTel - Enterprise BPMN 2.0 Orchestration with Zero-Touch Telemetry", and
`__version__ = "0.1.0"`. It executes BPMN on the SpiffWorkflow engine and routes BPMN, DMN, DSPy, SHACL, OWL,
Jinja2, SPARQL and OTEL inputs through one processor base class (`autotel/processors/base.py`). A Typer CLI
(`autotel/cli.py`) exposes the commands. The tree also carries `autotel/engines/seven_tick/`, a nested engine
subproject with its own `Makefile`, `requirements.txt` and `CLAUDE.md` (2,188 of the 2,596 tracked files).

## Install

Requirements come from `pyproject.toml`; `uv.lock` is committed at the root. Shell examples below use a `$`
prompt prefix; type the command without it.

```bash
$ git clone https://github.com/seanchatmangpt/autotel.git
$ cd autotel
$ uv sync                          # or: pip install -e '.[dev]'
$ uv run autotel version           # prints the AutoTel component version table
```

The `[project.scripts]` entry installs the `autotel` console script from `autotel.cli:app`.

Note: the root `Makefile` and `setup.sh` still reference `requirements.txt`, `bpmn_orchestrator.py` and
`autotel_prototype.py` at the repository root. None of those exist there at this commit (`requirements.txt` lives
only under `autotel/engines/seven_tick/`, `run_demo.py` only under `scripts/`), so the `make install`, `make lint`
and `make format` targets and `setup.sh` are stale and are not the way in.

## CLI

Every command in `autotel/cli.py` is wrapped by `otel_command` (`autotel/utils/helpers.py`), which opens a span
and instantiates `TelemetryManager` with LinkML validation required. Commands at this commit:

| Command | Purpose | Key options |
|---|---|---|
| `autotel version` | Print component version table | none |
| `autotel init` | Initialize with a config file | `--config`, `--telemetry-schema`, `--validation-level` |
| `autotel run <file.bpmn>` | Execute a BPMN workflow | `--input`, `--input-file`, `--process-id`, `--dmn`, `--output`, `--verbose` |
| `autotel list` | List workflows, processes or DMN decisions | `--workflows`, `--processes`, `--dmn`, `--all` |
| `autotel workflow` | Validate, inspect or export a workflow | `--validate`, `--info`, `--export` |
| `autotel validate <file>` | Validate OWL, SHACL, DSPy, BPMN, DMN or YAML | `--strict` |
| `autotel telemetry` | Show or export telemetry | `--stats`, `--export`, `--format` |
| `autotel dspy` | List or call DSPy signatures | `--list`, `--call`, `--input`, `--stats`, `--clear-cache` |
| `autotel pipeline` | Run the OWL / SHACL / DSPy semantic pipeline | `--execute`, `--owl`, `--shacl`, `--dspy`, `--input`, `--data` |
| `autotel jinja` | Render or validate Jinja template XML | `--process`, `--template`, `--variables`, `--data`, `--validate`, `--list` |
| `autotel otel` | Analyze or convert OTEL trace data | `--analyze`, `--convert`, `--file`, `--data`, `--spans`, `--metrics`, `--logs` |
| `autotel config` | Show or validate configuration | `--show`, `--validate` |

Example invocations (repository files named exist at this commit; `vars.json` and `traces.json` are
user-supplied runtime inputs and are not in the tree):

```bash
$ autotel run bpmn/autotel_camunda_example.bpmn --input '{"data": "test"}'
$ autotel list --workflows
$ autotel validate examples/sample_shacl.xml
$ autotel pipeline --execute --owl examples/sample_owl.xml --shacl examples/sample_shacl.xml \
    --dspy examples/sample_dspy.xml --input examples/sample_input.json
$ autotel jinja --process --template templates/processor_generator.xml --variables vars.json
$ autotel telemetry --stats
$ autotel otel --analyze --file traces.json
$ autotel config --show
```

Configuration is loaded through Confz (`autotel/config.py`: `DSPyConfig`, `WorkflowConfig`, model and signature
overrides). `examples/autotel_config.yaml` is the sample config. There is no global `--no-telemetry` switch in
`autotel/cli.py` at this commit; `otel_command` always constructs the telemetry manager.

## Project layout (at this commit)

```
autotel/
├── cli.py, config.py, __init__.py     Typer CLI, Confz config, package exports (__version__ = "0.1.0")
├── core/          framework.py, orchestrator.py, telemetry.py (TelemetryManager, TelemetryConfig)
├── engines/       hyperintelligent/ (optimizer and orchestrator modules), integrations/ (pico-SPARQL bridges),
│                  seven_tick/ (nested engine subproject; own Makefile, requirements.txt, CLAUDE.md)
├── factory/       compiler / linker / executor pipeline, ontology_compiler, validation_compiler, processors/
├── helpers/       contract.py, config/ loader, errors/, telemetry/ (span, metric), xml.py, helpers.py
├── processors/    base.py, registry.py, meta.py + bpmn, dmn, dspy, jinja, otel, owl, shacl, sparql, picosparql
├── schemas/       pydantic types per pillar, linkml.py, validation.py
├── stores/        base.py, registry.py, any_store.py + json, yaml, pickle, xml, parquet, sqlite, rdf_graph,
│                  picosparql and memory_cache stores
├── utils/         dspy_services.py, advanced_dspy_services.py, owl_integration.py, helpers.py
└── workflows/     spiff.py, autotel_camunda.py, camunda_engine.py, dmn_parser.py, execution_engine.py, telemetry_*
bpmn/              22 example BPMN files (26 files in total, incl. 3 DMN and 1 .llmtemp.xml)
examples/          sample OWL / SHACL / DSPy XML, YAML schemas, demo scripts, cli_usage.md
ontologies/        BPMN 2.0 and Scrum reference ontologies (RDF / OWL / SHACL)
schemas/           telemetry LinkML and YAML schemas
templates/         processor_generator.xml, email_templates.py
scripts/           run_demo.py, run_tests.py, generate_unified_processors.py, validation scripts
docs/              79 files: PRD.md, README.md, processors/, operation-dogfood/, design notes
tests/             108 Python modules (103 named test_*.py, plus conftest.py, factories.py and 3 helpers)
jira/, payments_evidence/   planning tickets and payment settlement OTEL-to-OCEL evidence
```

### Processors

`autotel/processors/base.py` defines `BaseProcessor` with a Pydantic `ProcessorConfig` and `ProcessorResult`;
`autotel/helpers/contract.py` supplies pre/postcondition decorators; `autotel/processors/meta.py` registers
per-processor metadata. Concrete processors: `bpmn_processor.py`, `dmn_processor.py`, `dspy_processor.py`,
`jinja_processor.py`, `otel_processor.py`, `owl_processor.py`, `shacl_processor.py`, `sparql_processor.py` and
`picosparql_processor.py`. DSPy signatures are declared in XML and served through `autotel/utils/dspy_services.py`.

### Stores

`autotel/stores/any_store.py` (`AnyStore`) picks a format backend from the file extension and registers
extensions through `register_store_extension`. Backends at this commit: JSON, YAML, Pickle, XML, Parquet, SQLite,
plus `rdf_graph.py`, `picosparql_store.py` and `memory_cache.py`. `examples/any_store_usage.py` shows the API.

### LinkML

LinkML is still present: `pyproject.toml` depends on `linkml-runtime`, `autotel/schemas/linkml.py` defines the
`LinkMLProcessor`, `otel_command` sets `require_linkml_validation=True`, and `schemas/*.linkml.yaml` hold the
telemetry schemas. SHACL (`pyshacl`) and OWL (`owlready2`, `rdflib`) run alongside it.

## Testing

Tests live under `tests/` (`testpaths = ["tests"]` in `pyproject.toml`; `pytest.ini` sets `-ra` and warning
filters). The former top-level scripts such as `test_all_processors_integration.py`, `test_pipeline.py` and
`test_any_store.py` are now `tests/` modules.

```bash
$ uv run pytest                                   # whole suite (marks: slow, integration, unit)
$ uv run pytest tests/test_bpmn_processor.py
$ uv run pytest tests/test_all_processors_integration.py
$ uv run pytest tests/test_any_store.py
$ uv run python scripts/run_tests.py all          # wrapper: fast | all | dspy | integration | slow | manual
```

`tests/factories.py` provides factory_boy fixtures; `tests/conftest.py` is the shared fixture module.

## Documentation

- `docs/README.md` and `docs/PRD.md` - product framing and requirements
- `docs/processors/` - per-processor docs; `docs/PYDANTIC-V2-PROCESSOR-REFACTOR.md` - the processor refactor guide
- `DEV-ROADMAP.md` - roadmap from the current BPMN system to the "v8" ontology-driven design
- `WORKING-BACKWARDS-AUTOTEL-V8-README.md`, `FORWARD_DEPLOYMENT.md` - v8 notes and portfolio context
- `autotel/engines/seven_tick/` - the nested engine's own `DEMO_README.md`, `7T-PROTOTYPE.md` and friends

## License

MIT, per `LICENSE` ("Copyright (c) 2024 AutoTel Prototype"); `pyproject.toml` declares `license = { text = "MIT" }`.

## Repository status

All rows are read from the remote tip of `main`, not from a local checkout. `R` below stands for `/Users/sac/autotel`
and `S` for the full tip sha `52c23c4b960e0d3ecd414b0bce5a35b565c8975d`; the commands were run as written.

| Item | Value | How it was derived |
|---|---|---|
| As-of commit | `52c23c4b96` | `git -C $R rev-parse --short=10 $S` |
| Branch | `main` (remote `https://github.com/seanchatmangpt/autotel.git`) | task brief; tip merge of PR #7 `test/payments-mutant-kill-fix3` |
| Primary language | Python: 94,633 `.py` lines vs 4,846 `.sh` lines (Markdown, 164,804 lines, is docs) | command A below |
| Active source lines | 94,633 `.py` lines (37,963 of them under `autotel/engines/seven_tick/`; 27,943 under `tests/`) | command A below |
| Tracked files | 2,596 | `git -C $R ls-tree -r --name-only $S \| wc -l` |
| Last commit date | 2026-09-29T15:44:08-07:00 | `git -C $R log -1 --format=%cI $S` |
| Status | dormant | last commit is 70 days before 2026-12-08; 0 commits since 2026-11-08 (command B below) |
| README at tip | last changed 2025-07-17 | `git -C $R log -1 --format=%cI $S -- README.md` |

Command A (lines per extension at the tip):

```bash
git -C $R ls-tree -r --name-only $S | grep -E '\.py$' | sed "s|^|$S:|" | xargs -n 200 git -C $R show | wc -l
```

Run the same pipeline with `\.sh$` and `\.md$` for the other two counts. Command B (commits in the last 30 days):

```bash
git -C $R log --since=2026-11-08 --format=%h $S | wc -l
```

Rule used: active = commit in the last 30 days; dormant = 30 to 365 days; archived = over a year or the docs say so.
