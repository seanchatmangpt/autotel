"""T015 — Tests for BPMNIntegration class in autotel/engines/integrations/bpmn_picosparql.py"""

import pytest
import rdflib
from rdflib import Graph, URIRef, Literal, Namespace, RDF, RDFS

from autotel.engines.integrations.bpmn_picosparql import BPMNIntegration


EX = Namespace("http://example.org/bpmn#")


class _FakeResult:
    def __init__(self, data):
        self.data = data


class _InMemoryStore:
    def __init__(self):
        self._graph = Graph()

    def add_triple(self, s, p, o):
        self._graph.add((s, p, o))

    def query(self, sparql: str):
        results = self._graph.query(sparql)
        stripped = sparql.strip().upper()
        if stripped.startswith("ASK"):
            return _FakeResult(bool(results))
        else:
            rows = []
            for row in results:
                if hasattr(row, "asdict"):
                    rows.append({k: str(v) for k, v in row.asdict().items()})
                else:
                    rows.append({str(var): str(val) for var, val in zip(results.vars, row) if val is not None})
            return _FakeResult(rows)


@pytest.fixture
def store_with_data():
    store = _InMemoryStore()
    store.add_triple(EX.Task1, RDF.type, EX.ServiceTask)
    store.add_triple(EX.Task1, RDFS.label, Literal("Send Email"))
    store.add_triple(EX.Task2, RDF.type, EX.ServiceTask)
    return store


@pytest.fixture
def empty_store():
    return _InMemoryStore()


class TestBPMNIntegrationInit:
    def test_stores_store(self, empty_store):
        integration = BPMNIntegration(empty_store)
        assert integration._store is empty_store


class TestBPMNIntegrationHandleServiceTask:
    def test_returns_dict(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "SELECT ?t WHERE { ?t a <http://example.org/bpmn#ServiceTask> }"
        result = integration.handle_service_task("task-001", sparql)
        assert isinstance(result, dict)

    def test_result_contains_task_id(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "SELECT ?t WHERE { ?t a <http://example.org/bpmn#ServiceTask> }"
        result = integration.handle_service_task("task-001", sparql)
        assert result["task_id"] == "task-001"

    def test_result_contains_results_key(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "SELECT ?t WHERE { ?t a <http://example.org/bpmn#ServiceTask> }"
        result = integration.handle_service_task("task-001", sparql)
        assert "results" in result

    def test_result_rows_populated(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "SELECT ?t WHERE { ?t a <http://example.org/bpmn#ServiceTask> }"
        result = integration.handle_service_task("task-001", sparql)
        assert len(result["results"]) == 2  # Task1, Task2

    def test_empty_store_returns_empty_results(self, empty_store):
        integration = BPMNIntegration(empty_store)
        sparql = "SELECT ?t WHERE { ?t a <http://example.org/bpmn#ServiceTask> }"
        result = integration.handle_service_task("task-empty", sparql)
        assert result["task_id"] == "task-empty"
        assert result["results"] == []


class TestBPMNIntegrationEvaluateGateway:
    def test_returns_true_when_condition_met(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "ASK { <http://example.org/bpmn#Task1> a <http://example.org/bpmn#ServiceTask> }"
        assert integration.evaluate_gateway(sparql) is True

    def test_returns_false_when_condition_not_met(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "ASK { <http://example.org/bpmn#Task1> a <http://example.org/bpmn#XORGateway> }"
        assert integration.evaluate_gateway(sparql) is False

    def test_returns_bool(self, store_with_data):
        integration = BPMNIntegration(store_with_data)
        sparql = "ASK { ?s ?p ?o }"
        result = integration.evaluate_gateway(sparql)
        assert isinstance(result, bool)

    def test_empty_graph_returns_false(self, empty_store):
        integration = BPMNIntegration(empty_store)
        sparql = "ASK { ?s ?p ?o }"
        assert integration.evaluate_gateway(sparql) is False


class TestIntegrationsPackageExports:
    def test_all_three_classes_importable(self):
        from autotel.engines.integrations import OWLIntegration, DSPyIntegration, BPMNIntegration
        assert OWLIntegration is not None
        assert DSPyIntegration is not None
        assert BPMNIntegration is not None

    def test_no_import_error(self):
        """Importing the package should not raise ImportError."""
        import importlib
        mod = importlib.import_module("autotel.engines.integrations")
        assert hasattr(mod, "OWLIntegration")
        assert hasattr(mod, "DSPyIntegration")
        assert hasattr(mod, "BPMNIntegration")
