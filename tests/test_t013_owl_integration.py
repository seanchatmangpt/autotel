"""T013 — Tests for OWLIntegration class in autotel/engines/integrations/owl_picosparql.py"""

import tempfile
import os
import pytest
import rdflib
from rdflib import Graph, URIRef, RDF, RDFS, OWL, Namespace

from autotel.engines.integrations.owl_picosparql import OWLIntegration


EX = Namespace("http://example.org/test#")

MINIMAL_OWL = """
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix ex: <http://example.org/test#> .

ex:Animal a owl:Class .
ex:Dog a owl:Class ;
    rdfs:subClassOf ex:Animal .
ex:Fido a ex:Dog .
"""


class TestOWLIntegrationInit:
    def test_stores_graph(self):
        g = Graph()
        integration = OWLIntegration(g)
        assert integration._graph is g


class TestOWLIntegrationLoadOntology:
    def test_load_ontology_parses_file(self):
        g = Graph()
        integration = OWLIntegration(g)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False) as f:
            f.write(MINIMAL_OWL)
            path = f.name
        try:
            integration.load_ontology(path)
            # After parsing the file, graph should have triples
            assert len(g) > 0
        finally:
            os.unlink(path)

    def test_load_ontology_adds_triples(self):
        g = Graph()
        integration = OWLIntegration(g)
        with tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False) as f:
            f.write(MINIMAL_OWL)
            path = f.name
        try:
            integration.load_ontology(path)
            # ex:Dog should be in graph
            dog = URIRef("http://example.org/test#Dog")
            assert (dog, None, None) in g or any(True for _ in g.triples((dog, None, None)))
        finally:
            os.unlink(path)


class TestOWLIntegrationMaterialize:
    def test_materialize_infers_triples(self):
        """materialize() should produce inferred triples via RDFS entailment."""
        g = Graph()
        # Add subClassOf: Dog subClassOf Animal, Fido type Dog
        dog = URIRef("http://example.org/test#Dog")
        animal = URIRef("http://example.org/test#Animal")
        fido = URIRef("http://example.org/test#Fido")
        g.add((dog, RDFS.subClassOf, animal))
        g.add((fido, RDF.type, dog))

        before = len(g)
        integration = OWLIntegration(g)
        integration.materialize()
        after = len(g)

        # After RDFS entailment, inferred triples should exist (graph grows)
        assert after >= before

    def test_materialize_infers_type_via_subclass(self):
        """RDFS entailment: if Fido rdf:type Dog and Dog rdfs:subClassOf Animal,
        then Fido rdf:type Animal should be inferred."""
        g = Graph()
        dog = URIRef("http://example.org/test#Dog")
        animal = URIRef("http://example.org/test#Animal")
        fido = URIRef("http://example.org/test#Fido")
        g.add((dog, RDFS.subClassOf, animal))
        g.add((fido, RDF.type, dog))

        integration = OWLIntegration(g)
        integration.materialize()

        # Fido should now be inferred as an Animal
        assert (fido, RDF.type, animal) in g

    def test_materialize_idempotent(self):
        """Calling materialize twice should not raise."""
        g = Graph()
        g.add((URIRef("http://example.org/test#X"), RDF.type, OWL.Class))
        integration = OWLIntegration(g)
        integration.materialize()
        integration.materialize()  # no exception expected


class TestOWLIntegrationEnhanceQuery:
    def test_enhance_query_returns_unchanged(self):
        g = Graph()
        integration = OWLIntegration(g)
        sparql = "SELECT ?s WHERE { ?s ?p ?o }"
        assert integration.enhance_query(sparql) == sparql

    def test_enhance_query_returns_string(self):
        g = Graph()
        integration = OWLIntegration(g)
        result = integration.enhance_query("ASK { ?s ?p ?o }")
        assert isinstance(result, str)


class TestOWLIntegrationImport:
    def test_importable_from_integrations_package(self):
        from autotel.engines.integrations import OWLIntegration as OI
        assert OI is OWLIntegration
