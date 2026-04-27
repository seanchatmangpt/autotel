"""
Tests for shacl7t_optimized.py bare-except fixes (T002-035).

Verifies that the three formerly-bare-except clauses are now fail-closed:
- _check_property_exists_fast inner except: returns False (not True)
- _count_property_values_fast inner except: returns 0 (not 1)

Uses plain Python fakes via module-level monkey-patching of lib7t.
"""

import sys
import types
import importlib
import pytest


def _make_fake_lib7t(
    intern_raises=None,
    shacl_check_class_raises=None,
    shacl_check_min_count_raises=None,
    s7t_ask_pattern_raises=None,
    s7t_get_objects_raises=None,
    shacl_check_min_count_return=1,
    s7t_ask_pattern_return=0,
    s7t_get_objects_return=None,
):
    """Build a fake lib7t module object with configurable behaviour."""

    class FakeLib7t:
        def s7t_create_engine(self):
            return 1  # non-NULL engine pointer

        def s7t_intern_string(self, engine, s):
            if intern_raises is not None:
                raise intern_raises
            return hash(s) & 0xFFFFFFFF

        def s7t_add_triple(self, engine, s, p, o):
            pass

        def s7t_ask_pattern(self, engine, s, p, o):
            if s7t_ask_pattern_raises is not None:
                raise s7t_ask_pattern_raises
            return s7t_ask_pattern_return

        def shacl_check_min_count(self, engine, node, prop, min_count):
            if shacl_check_min_count_raises is not None:
                raise shacl_check_min_count_raises
            return shacl_check_min_count_return

        def shacl_check_max_count(self, engine, node, prop, max_count):
            return 1

        def shacl_check_class(self, engine, node, cls):
            if shacl_check_class_raises is not None:
                raise shacl_check_class_raises
            return 1

        def s7t_get_objects(self, engine, prop, node, count_ptr):
            if s7t_get_objects_raises is not None:
                raise s7t_get_objects_raises
            if s7t_get_objects_return is not None:
                return s7t_get_objects_return
            return None

    return FakeLib7t()


def _load_module_with_fake_lib7t(fake_lib7t):
    """
    Load (or reload) shacl7t_optimized with lib7t replaced by fake_lib7t.

    We inject the fake into sys.modules before loading so the module-level
    try/except that calls ctypes.CDLL never runs; instead we patch
    RUNTIME_AVAILABLE and lib7t directly after import.
    """
    module_name = "autotel.engines.seven_tick.shacl7t_optimized"

    # Remove any previously cached version so we get a fresh load.
    for key in list(sys.modules.keys()):
        if key == module_name:
            del sys.modules[key]

    # Import fresh copy.
    mod = importlib.import_module(module_name)

    # Patch module-level globals so the fake lib is used in methods.
    mod.lib7t = fake_lib7t
    mod.RUNTIME_AVAILABLE = True

    return mod


def _make_engines(mod):
    """Instantiate OptimizedSPARQL and OptimizedSHACL from the given module."""
    sparql = mod.OptimizedSPARQL.__new__(mod.OptimizedSPARQL)
    sparql.engine = 1
    sparql.string_cache = {}

    shacl = mod.OptimizedSHACL.__new__(mod.OptimizedSHACL)
    shacl.sparql = sparql
    shacl.shapes = {}

    return sparql, shacl


# ---------------------------------------------------------------------------
# Test: _check_property_exists_fast returns False (not True) on error
# ---------------------------------------------------------------------------

def test_check_property_exists_returns_false_on_error():
    """
    When the inner C-primitive fallback raises, _has_property_value_fast
    must return False (fail-closed), not True (the old fail-open value).
    """
    # Both the primary and fallback C primitives raise to hit the bare-except path.
    fake = _make_fake_lib7t(
        shacl_check_min_count_raises=RuntimeError("simulated C failure"),
        s7t_ask_pattern_raises=RuntimeError("simulated fallback failure"),
    )
    mod = _load_module_with_fake_lib7t(fake)
    sparql, shacl = _make_engines(mod)

    result = shacl._has_property_value_fast("ex:Node1", "ex:someProp")
    assert result is False, (
        f"Expected False (fail-closed) but got {result!r}. "
        "The old bare 'except: return True' was fail-open."
    )


# ---------------------------------------------------------------------------
# Test: _count_property_values_fast returns 0 (not 1) on error
# ---------------------------------------------------------------------------

def test_count_property_returns_zero_on_error():
    """
    When both the primary and fallback C paths raise, _count_property_values_fast
    must return 0 (fail-closed), not 1 (the old fail-open value).
    """
    fake = _make_fake_lib7t(
        s7t_get_objects_raises=RuntimeError("simulated get_objects failure"),
        shacl_check_min_count_raises=RuntimeError("simulated min_count failure"),
    )
    mod = _load_module_with_fake_lib7t(fake)
    sparql, shacl = _make_engines(mod)

    result = shacl._count_property_values_fast("ex:Node1", "ex:someProp")
    assert result == 0, (
        f"Expected 0 (fail-closed) but got {result!r}. "
        "The old bare 'except: return 1' was fail-open."
    )
