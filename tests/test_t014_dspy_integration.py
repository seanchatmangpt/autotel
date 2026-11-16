"""T014 — Tests for DSPyIntegration class in autotel/engines/integrations/dspy_picosparql.py"""

import pytest
import rdflib
from rdflib import Graph, URIRef, Literal, Namespace, RDF, RDFS

from autotel.engines.integrations.dspy_picosparql import DSPyIntegration


EX = Namespace("http://example.org/test#")


class _FakeResult:
    """Simulates a StoreResult with a .data attribute."""
    def __init__(self, data):
        self.data = data


class _InMemoryStore:
    """Minimal in-memory SPARQL store for testing, backed by rdflib."""

    def __init__(self):
        self._graph = Graph()

    def add_triple(self, s, p, o):
        self._graph.add((s, p, o))

    def query(self, sparql: str):
        results = self._graph.query(sparql)
        # Detect query type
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
    store.add_triple(EX.Alice, RDF.type, EX.Person)
    store.add_triple(EX.Alice, RDFS.label, Literal("Alice"))
    store.add_triple(EX.Bob, RDF.type, EX.Person)
    return store


@pytest.fixture
def empty_store():
    return _InMemoryStore()


class TestDSPyIntegrationInit:
    def test_stores_store(self, empty_store):
        integration = DSPyIntegration(empty_store)
        assert integration._store is empty_store


class TestDSPyIntegrationInjectContext:
    def test_inject_context_prepends_results(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "SELECT ?s WHERE { ?s a <http://example.org/test#Person> }"
        result = integration.inject_context("Tell me about people.", sparql)
        assert "Context:" in result
        assert "Tell me about people." in result

    def test_inject_context_context_before_prompt(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "SELECT ?s WHERE { ?s a <http://example.org/test#Person> }"
        result = integration.inject_context("My prompt", sparql)
        context_pos = result.index("Context:")
        prompt_pos = result.index("My prompt")
        assert context_pos < prompt_pos

    def test_inject_context_no_results_returns_prompt_unchanged(self, empty_store):
        integration = DSPyIntegration(empty_store)
        sparql = "SELECT ?s WHERE { ?s a <http://example.org/test#NoSuchClass> }"
        prompt = "Original prompt text."
        result = integration.inject_context(prompt, sparql)
        assert result == prompt

    def test_inject_context_returns_string(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "SELECT ?s WHERE { ?s a <http://example.org/test#Person> }"
        result = integration.inject_context("prompt", sparql)
        assert isinstance(result, str)


class TestDSPyIntegrationVerifyFact:
    def test_verify_fact_true_when_pattern_matches(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "ASK { <http://example.org/test#Alice> a <http://example.org/test#Person> }"
        assert integration.verify_fact("Alice is a Person", sparql) is True

    def test_verify_fact_false_when_no_match(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "ASK { <http://example.org/test#Alice> a <http://example.org/test#Robot> }"
        assert integration.verify_fact("Alice is a Robot", sparql) is False

    def test_verify_fact_returns_bool(self, store_with_data):
        integration = DSPyIntegration(store_with_data)
        sparql = "ASK { ?s ?p ?o }"
        result = integration.verify_fact("something exists", sparql)
        assert isinstance(result, bool)

    def test_verify_fact_empty_graph(self, empty_store):
        integration = DSPyIntegration(empty_store)
        sparql = "ASK { ?s ?p ?o }"
        assert integration.verify_fact("anything", sparql) is False


class TestDSPyIntegrationImport:
    def test_importable_from_integrations_package(self):
        from autotel.engines.integrations import DSPyIntegration as DI
        assert DI is DSPyIntegration
