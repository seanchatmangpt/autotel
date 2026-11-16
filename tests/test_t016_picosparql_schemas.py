"""T016 — Tests for Pydantic v2 models in autotel/schemas/picosparql_types.py"""

import pytest
from pydantic import ValidationError

from autotel.schemas.picosparql_types import (
    PicosecondEngineConfig,
    SPARQLQuery,
    QueryResult,
)


class TestPicosecondEngineConfig:
    def test_basic_construction(self):
        cfg = PicosecondEngineConfig(endpoint="http://localhost:7200/sparql")
        assert cfg.endpoint == "http://localhost:7200/sparql"
        assert cfg.timeout_ms == 5000
        assert cfg.max_results == 1000

    def test_custom_timeout_and_max_results(self):
        cfg = PicosecondEngineConfig(endpoint="http://example.com/sparql", timeout_ms=1000, max_results=500)
        assert cfg.timeout_ms == 1000
        assert cfg.max_results == 500

    def test_endpoint_required(self):
        with pytest.raises(ValidationError):
            PicosecondEngineConfig()  # type: ignore

    def test_timeout_ms_must_be_positive(self):
        with pytest.raises(ValidationError):
            PicosecondEngineConfig(endpoint="http://example.com/sparql", timeout_ms=0)

    def test_max_results_must_be_positive(self):
        with pytest.raises(ValidationError):
            PicosecondEngineConfig(endpoint="http://example.com/sparql", max_results=0)

    def test_endpoint_is_string(self):
        cfg = PicosecondEngineConfig(endpoint="http://example.com/sparql")
        assert isinstance(cfg.endpoint, str)


class TestSPARQLQuery:
    def test_select_query(self):
        q = SPARQLQuery(query="SELECT ?s WHERE { ?s ?p ?o }", query_type="SELECT")
        assert q.query_type == "SELECT"

    def test_ask_query(self):
        q = SPARQLQuery(query="ASK { ?s ?p ?o }", query_type="ASK")
        assert q.query_type == "ASK"

    def test_construct_query(self):
        q = SPARQLQuery(query="CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }", query_type="CONSTRUCT")
        assert q.query_type == "CONSTRUCT"

    def test_update_query(self):
        q = SPARQLQuery(query="INSERT DATA { <http://x.y/z> a <http://x.y/T> }", query_type="UPDATE")
        assert q.query_type == "UPDATE"

    def test_invalid_query_type_rejected(self):
        with pytest.raises(ValidationError):
            SPARQLQuery(query="DESCRIBE ?s", query_type="DESCRIBE")  # type: ignore

    def test_query_required(self):
        with pytest.raises(ValidationError):
            SPARQLQuery(query_type="SELECT")  # type: ignore

    def test_query_type_required(self):
        with pytest.raises(ValidationError):
            SPARQLQuery(query="SELECT ?s WHERE { ?s ?p ?o }")  # type: ignore

    def test_query_is_string(self):
        q = SPARQLQuery(query="ASK { ?s ?p ?o }", query_type="ASK")
        assert isinstance(q.query, str)


class TestQueryResult:
    def test_basic_construction(self):
        result = QueryResult(rows=[{"s": "http://example.org/Alice"}], elapsed_ms=1.5)
        assert len(result.rows) == 1
        assert result.elapsed_ms == 1.5

    def test_empty_rows(self):
        result = QueryResult(rows=[], elapsed_ms=0.1)
        assert result.rows == []

    def test_multiple_rows(self):
        rows = [{"s": "http://a.b/x"}, {"s": "http://a.b/y"}]
        result = QueryResult(rows=rows, elapsed_ms=2.0)
        assert len(result.rows) == 2

    def test_elapsed_ms_required(self):
        with pytest.raises(ValidationError):
            QueryResult(rows=[])  # type: ignore

    def test_rows_required(self):
        with pytest.raises(ValidationError):
            QueryResult(elapsed_ms=1.0)  # type: ignore

    def test_elapsed_ms_is_float(self):
        result = QueryResult(rows=[], elapsed_ms=3)
        assert isinstance(result.elapsed_ms, float)

    def test_rows_is_list(self):
        result = QueryResult(rows=[{"key": "val"}], elapsed_ms=0.5)
        assert isinstance(result.rows, list)


class TestSchemaImport:
    def test_all_models_importable(self):
        from autotel.schemas.picosparql_types import (
            PicosecondEngineConfig,
            SPARQLQuery,
            QueryResult,
        )
        assert PicosecondEngineConfig is not None
        assert SPARQLQuery is not None
        assert QueryResult is not None
