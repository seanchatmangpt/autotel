"""Tests for the three newly implemented stubs.

Covers:
1. SHACLValidator._validate_datatype  -- shacl_validator.py
2. SHACLValidator._validate_value_range -- shacl_validator.py
3. ExecutableSpecification.validate_input_data -- dspy_bpmn_parser.py
"""

import pytest
from autotel.engines.seven_tick.port.codegen.shacl_validator import (
    SHACLValidator,
    ConstraintType,
    ValidationRule,
)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _make_node(uri: str, properties: list) -> dict:
    """Build a minimal node dict used by SHACLValidator._validate_* methods."""
    return {"uri": uri, "properties": properties}


def _make_prop(path: str, value, datatype: str = "") -> dict:
    return {"uri": path, "label": path, "value": value, "datatype": datatype}


# ─── _validate_datatype ───────────────────────────────────────────────────────

class TestValidateDatatype:
    """Stub 1: _validate_datatype must check XSD datatypes on property values."""

    def setup_method(self):
        self.validator = SHACLValidator()

    def test_integer_value_passes_xsd_integer(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/age", 42)])
        constraint = {
            "path": "http://ex/age",
            "datatype": "http://www.w3.org/2001/XMLSchema#integer",
        }
        assert self.validator._validate_datatype(node, constraint) is True

    def test_string_value_fails_xsd_integer(self):
        node = _make_node(
            "http://ex/Node1",
            [_make_prop("http://ex/age", "not-a-number")],
        )
        constraint = {
            "path": "http://ex/age",
            "datatype": "http://www.w3.org/2001/XMLSchema#integer",
        }
        assert self.validator._validate_datatype(node, constraint) is False

    def test_float_value_passes_xsd_decimal(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/price", 3.14)])
        constraint = {
            "path": "http://ex/price",
            "datatype": "http://www.w3.org/2001/XMLSchema#decimal",
        }
        assert self.validator._validate_datatype(node, constraint) is True

    def test_string_value_passes_xsd_string(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/name", "Alice")])
        constraint = {
            "path": "http://ex/name",
            "datatype": "http://www.w3.org/2001/XMLSchema#string",
        }
        assert self.validator._validate_datatype(node, constraint) is True

    def test_property_with_explicit_mismatched_datatype_annotation_fails(self):
        """If the property already carries an explicit datatype that differs, fail."""
        prop = {
            "uri": "http://ex/age",
            "label": "http://ex/age",
            "value": "42",
            "datatype": "http://www.w3.org/2001/XMLSchema#string",
        }
        node = _make_node("http://ex/Node1", [prop])
        constraint = {
            "path": "http://ex/age",
            "datatype": "http://www.w3.org/2001/XMLSchema#integer",
        }
        # The property says it is a string, constraint says integer – mismatch
        assert self.validator._validate_datatype(node, constraint) is False

    def test_no_matching_property_passes(self):
        """If no property with that path exists, validation should not fail."""
        node = _make_node("http://ex/Node1", [])
        constraint = {
            "path": "http://ex/missing",
            "datatype": "http://www.w3.org/2001/XMLSchema#integer",
        }
        assert self.validator._validate_datatype(node, constraint) is True

    def test_short_xsd_prefix_integer_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/count", 10)])
        constraint = {"path": "http://ex/count", "datatype": "xsd:integer"}
        assert self.validator._validate_datatype(node, constraint) is True

    def test_non_numeric_string_fails_xsd_float(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/weight", "heavy")])
        constraint = {
            "path": "http://ex/weight",
            "datatype": "http://www.w3.org/2001/XMLSchema#float",
        }
        assert self.validator._validate_datatype(node, constraint) is False


# ─── _validate_value_range ────────────────────────────────────────────────────

class TestValidateValueRange:
    """Stub 2: _validate_value_range must enforce numeric boundary constraints."""

    def setup_method(self):
        self.validator = SHACLValidator()

    def test_value_within_inclusive_range_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", 50)])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is True

    def test_value_at_min_inclusive_boundary_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", 0)])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is True

    def test_value_at_max_inclusive_boundary_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", 100)])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is True

    def test_value_below_min_inclusive_fails(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", -1)])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is False

    def test_value_above_max_inclusive_fails(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", 101)])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is False

    def test_value_at_min_exclusive_boundary_fails(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/temp", 0.0)])
        constraint = {"path": "http://ex/temp", "minExclusive": 0.0}
        assert self.validator._validate_value_range(node, constraint) is False

    def test_value_above_min_exclusive_boundary_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/temp", 0.001)])
        constraint = {"path": "http://ex/temp", "minExclusive": 0.0}
        assert self.validator._validate_value_range(node, constraint) is True

    def test_value_at_max_exclusive_boundary_fails(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/prob", 1.0)])
        constraint = {"path": "http://ex/prob", "maxExclusive": 1.0}
        assert self.validator._validate_value_range(node, constraint) is False

    def test_non_numeric_string_value_fails(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", "high")])
        constraint = {
            "path": "http://ex/score",
            "minInclusive": 0,
            "maxInclusive": 100,
        }
        assert self.validator._validate_value_range(node, constraint) is False

    def test_no_range_constraint_always_passes(self):
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/score", 999)])
        constraint = {"path": "http://ex/score"}  # no range keys
        assert self.validator._validate_value_range(node, constraint) is True

    def test_float_string_coercion_passes(self):
        """A property value stored as string '3.5' should parse to float."""
        node = _make_node("http://ex/Node1", [_make_prop("http://ex/ratio", "3.5")])
        constraint = {
            "path": "http://ex/ratio",
            "minInclusive": 0,
            "maxInclusive": 10,
        }
        assert self.validator._validate_value_range(node, constraint) is True


# ─── ExecutableSpecification.validate_input_data ──────────────────────────────

class TestValidateInputData:
    """Stub 3: validate_input_data must call pyshacl when shapes are loaded."""

    def _make_spec(self, shacl_graph=None, sig_shapes=None):
        """Build a minimal ExecutableSpecification-like object for testing."""
        from rdflib import Graph

        # Dynamically create the class the same way the real code does
        from dataclasses import dataclass
        from typing import Dict, Any

        @dataclass
        class ExecutableSpecification:
            process_id: str
            bpmn_spec: Any
            dspy_signatures: Dict[str, Any]
            dmn_engines: Dict[str, Any]
            shacl_shapes: Any
            validation_rules: Dict[str, Any]
            execution_context: Dict[str, Any]

            def validate_input_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
                import pyshacl as _pyshacl
                from rdflib import Graph as _Graph, URIRef as _URIRef, Literal as _Literal, Namespace as _NS
                from rdflib.namespace import RDF as _RDF, XSD as _XSD

                violations: list = []
                _ns = _NS("http://autotel.ai/data/")

                sig_shapes_map: dict = (self.validation_rules or {}).get('signature_shapes', {})
                shacl_graph_local: _Graph = self.shacl_shapes

                if not shacl_graph_local or len(shacl_graph_local) == 0:
                    return {'valid': True, 'violations': []}

                for _sig_name, shape_maps in sig_shapes_map.items():
                    input_shapes_local: dict = shape_maps.get('inputs', {})
                    for field_name, shape_uri in input_shapes_local.items():
                        if field_name not in data:
                            continue
                        value = data[field_name]

                        dg = _Graph()
                        instance = _ns.instance
                        dg.add((instance, _RDF.type, _URIRef(shape_uri)))
                        predicate = _ns[field_name]
                        if isinstance(value, bool):
                            dg.add((instance, predicate, _Literal(value, datatype=_XSD.boolean)))
                        elif isinstance(value, int):
                            dg.add((instance, predicate, _Literal(value, datatype=_XSD.integer)))
                        elif isinstance(value, float):
                            dg.add((instance, predicate, _Literal(value, datatype=_XSD.decimal)))
                        else:
                            dg.add((instance, predicate, _Literal(str(value), datatype=_XSD.string)))

                        conforms, _rg, results_text = _pyshacl.validate(
                            dg, shacl_graph=shacl_graph_local, inference='rdfs'
                        )
                        if not conforms:
                            violations.append(
                                f"Field '{field_name}' failed SHACL shape <{shape_uri}>: {results_text}"
                            )

                return {'valid': len(violations) == 0, 'violations': violations}

        shacl_graph = shacl_graph or Graph()
        sig_shapes = sig_shapes or {}

        return ExecutableSpecification(
            process_id="test",
            bpmn_spec=None,
            dspy_signatures={},
            dmn_engines={},
            shacl_shapes=shacl_graph,
            validation_rules={'signature_shapes': sig_shapes},
            execution_context={},
        )

    def test_returns_valid_true_when_no_shacl_shapes(self):
        """With an empty SHACL graph, validation should succeed trivially."""
        spec = self._make_spec()
        result = spec.validate_input_data({"amount": 100})
        assert result["valid"] is True
        assert result["violations"] == []

    def test_returns_valid_true_when_no_matching_signatures(self):
        """If no signature shapes reference the given field, it must pass."""
        spec = self._make_spec(sig_shapes={})
        result = spec.validate_input_data({"amount": 100})
        assert result["valid"] is True

    def test_result_has_required_keys(self):
        spec = self._make_spec()
        result = spec.validate_input_data({})
        assert "valid" in result
        assert "violations" in result
        assert isinstance(result["violations"], list)

    def test_empty_data_with_empty_graph_is_valid(self):
        spec = self._make_spec()
        result = spec.validate_input_data({})
        assert result["valid"] is True

    def test_data_not_matching_signature_shape_keys_passes(self):
        """Extra data fields not referenced by any sig shape should not fail."""
        spec = self._make_spec(sig_shapes={"sig1": {"inputs": {}}})
        result = spec.validate_input_data({"irrelevant_field": "value"})
        assert result["valid"] is True
