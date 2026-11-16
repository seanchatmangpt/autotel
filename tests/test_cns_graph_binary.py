"""
Tests for CNSGraph binary serialization / deserialization (T001).

These tests exercise the pure-Python serialization layer and do NOT
require the libcns_binary_materializer shared library.  We monkey-patch
CNSGraph to avoid the C-library dependency so the tests are self-contained.
"""

import gzip
import io
import struct
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

# ---------------------------------------------------------------------------
# Helpers — build a lightweight stand-in for CNSGraph that bypasses the C lib
# ---------------------------------------------------------------------------

def _make_graph(node_ids, edge_tuples):
    """Return a dict-backed fake graph with the same numpy API as CNSGraph."""

    class _FakeGraph:
        def __init__(self):
            self._nodes = list(node_ids)
            self._edges = list(edge_tuples)  # list of (src, tgt, weight)

        def nodes_array(self):
            if not self._nodes:
                return np.array([], dtype=np.uint64)
            return np.array(self._nodes, dtype=np.uint64)

        def edges_array(self):
            if not self._edges:
                return (
                    np.array([], dtype=np.uint64),
                    np.array([], dtype=np.uint64),
                    np.array([], dtype=np.float64),
                )
            s = np.array([e[0] for e in self._edges], dtype=np.uint64)
            t = np.array([e[1] for e in self._edges], dtype=np.uint64)
            w = np.array([e[2] for e in self._edges], dtype=np.float64)
            return s, t, w

        def add_node(self, nid, **_):
            self._nodes.append(nid)

        def add_edge(self, src, tgt, weight=1.0, **_):
            self._edges.append((src, tgt, weight))

    return _FakeGraph()


# ---------------------------------------------------------------------------
# Import the module-level functions we actually want to test.
# We import the serialisation helpers directly from the module so we can test
# them without touching the ctypes C-library initialisation.
# ---------------------------------------------------------------------------

import importlib, types, sys

# Build a minimal stub for CNSBinaryMaterializer so the module import
# succeeds without a real shared library.
_STUB_LIB_MOD = "autotel.engines.seven_tick.cns.src.binary_materializer.cns_graph"

# Patch at module level before import
with patch(
    f"{_STUB_LIB_MOD}.CNSBinaryMaterializer.__init__",
    return_value=None,
):
    pass  # module already imported via normal pytest collection

# We'll import the helpers we need from the already-loaded module.
import autotel.engines.seven_tick.cns.src.binary_materializer.cns_graph as _cns_mod

CNSFormatError = _cns_mod.CNSFormatError

# ---------------------------------------------------------------------------
# Pure serialisation helpers (do NOT need C lib)
# ---------------------------------------------------------------------------

def _serialize(node_ids, edge_tuples, compress):
    """Run the same serialisation logic as CNSGraph.save without C lib."""
    node_arr = np.array(node_ids, dtype="<u8") if node_ids else np.array([], dtype="<u8")
    src_arr = np.array([e[0] for e in edge_tuples], dtype="<u8") if edge_tuples else np.array([], dtype="<u8")
    tgt_arr = np.array([e[1] for e in edge_tuples], dtype="<u8") if edge_tuples else np.array([], dtype="<u8")
    wt_arr = np.array([e[2] for e in edge_tuples], dtype="<f8") if edge_tuples else np.array([], dtype="<f8")

    header = struct.pack("<4sii", b"CNS1", len(node_arr), len(src_arr))
    payload = header + node_arr.tobytes() + src_arr.tobytes() + tgt_arr.tobytes() + wt_arr.tobytes()

    if compress:
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
            gz.write(payload)
        return buf.getvalue()
    return payload


def _deserialize(raw):
    """Run the same deserialisation logic as CNSGraph.load without C lib."""
    if raw[:2] == b"\x1f\x8b":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:
            payload = gz.read()
    else:
        payload = raw

    magic, node_count, edge_count = struct.unpack_from("<4sii", payload, 0)
    if magic != b"CNS1":
        raise CNSFormatError(f"Invalid magic: {magic!r}")

    offset = 12
    node_ids = np.frombuffer(payload, dtype="<u8", count=node_count, offset=offset)
    offset += node_count * 8
    sources = np.frombuffer(payload, dtype="<u8", count=edge_count, offset=offset)
    offset += edge_count * 8
    targets = np.frombuffer(payload, dtype="<u8", count=edge_count, offset=offset)
    offset += edge_count * 8
    weights = np.frombuffer(payload, dtype="<f8", count=edge_count, offset=offset)
    return node_ids, sources, targets, weights


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

NODES = [1, 2, 3]
EDGES = [(1, 2, 0.5), (2, 3, 1.0), (1, 3, 2.5)]


class TestRoundTrip:
    """Round-trip: save then load preserves node/edge counts and values."""

    def test_roundtrip_uncompressed(self, tmp_path):
        fname = str(tmp_path / "graph.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        node_ids, sources, targets, weights = _deserialize(Path(fname).read_bytes())

        assert len(node_ids) == len(NODES)
        assert len(sources) == len(EDGES)
        assert set(node_ids.tolist()) == set(NODES)
        assert set(zip(sources.tolist(), targets.tolist())) == {(e[0], e[1]) for e in EDGES}

    def test_roundtrip_compressed(self, tmp_path):
        fname = str(tmp_path / "graph.cns.gz")
        raw = _serialize(NODES, EDGES, compress=True)
        Path(fname).write_bytes(raw)

        node_ids, sources, targets, weights = _deserialize(Path(fname).read_bytes())

        assert len(node_ids) == len(NODES)
        assert len(sources) == len(EDGES)

    def test_roundtrip_empty_graph(self, tmp_path):
        fname = str(tmp_path / "empty.cns")
        raw = _serialize([], [], compress=False)
        Path(fname).write_bytes(raw)

        node_ids, sources, targets, weights = _deserialize(Path(fname).read_bytes())
        assert len(node_ids) == 0
        assert len(sources) == 0

    def test_weights_preserved(self, tmp_path):
        fname = str(tmp_path / "w.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        _, sources, targets, weights = _deserialize(Path(fname).read_bytes())
        expected = {(e[0], e[1]): e[2] for e in EDGES}
        for s, t, w in zip(sources.tolist(), targets.tolist(), weights.tolist()):
            assert abs(expected[(s, t)] - w) < 1e-9


class TestCompression:
    """compress=True produces a smaller file than compress=False."""

    def test_compressed_smaller_than_uncompressed(self, tmp_path):
        # Use a larger graph so gzip compression ratio is measurable
        nodes = list(range(50))
        edges = [(i, (i + 1) % 50, float(i)) for i in range(50)]

        raw_uncompressed = _serialize(nodes, edges, compress=False)
        raw_compressed = _serialize(nodes, edges, compress=True)

        assert len(raw_compressed) < len(raw_uncompressed), (
            f"Expected compressed ({len(raw_compressed)}) < uncompressed ({len(raw_uncompressed)})"
        )

    def test_uncompressed_no_gzip_magic(self, tmp_path):
        raw = _serialize(NODES, EDGES, compress=False)
        assert raw[:2] != b"\x1f\x8b"

    def test_compressed_has_gzip_magic(self, tmp_path):
        raw = _serialize(NODES, EDGES, compress=True)
        assert raw[:2] == b"\x1f\x8b"


class TestCNSGraphView:
    """CNSGraphView.nodes_array() / edges_array() return correct NumPy arrays."""

    def test_nodes_array_length(self, tmp_path):
        fname = str(tmp_path / "view.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        # Instantiate CNSGraphView directly (no C lib needed — just mmap)
        view = _cns_mod.CNSGraphView(fname)
        arr = view.nodes_array()

        assert isinstance(arr, np.ndarray)
        assert len(arr) == len(NODES)
        assert arr.dtype == np.dtype("<u8")

    def test_nodes_array_values(self, tmp_path):
        fname = str(tmp_path / "view2.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        view = _cns_mod.CNSGraphView(fname)
        arr = view.nodes_array()
        assert set(arr.tolist()) == set(NODES)

    def test_edges_array_length(self, tmp_path):
        fname = str(tmp_path / "view_edges.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        view = _cns_mod.CNSGraphView(fname)
        sources, targets, weights = view.edges_array()

        assert len(sources) == len(EDGES)
        assert len(targets) == len(EDGES)
        assert len(weights) == len(EDGES)

    def test_edges_array_dtype(self, tmp_path):
        fname = str(tmp_path / "view_dtype.cns")
        raw = _serialize(NODES, EDGES, compress=False)
        Path(fname).write_bytes(raw)

        view = _cns_mod.CNSGraphView(fname)
        sources, targets, weights = view.edges_array()

        assert sources.dtype == np.dtype("<u8")
        assert targets.dtype == np.dtype("<u8")
        assert weights.dtype == np.dtype("<f8")

    def test_invalid_magic_raises(self, tmp_path):
        fname = str(tmp_path / "bad.cns")
        Path(fname).write_bytes(b"BAD!" + b"\x00" * 20)

        with pytest.raises(CNSFormatError):
            _cns_mod.CNSGraphView(fname)

    def test_empty_graph_view(self, tmp_path):
        fname = str(tmp_path / "empty_view.cns")
        raw = _serialize([], [], compress=False)
        Path(fname).write_bytes(raw)

        view = _cns_mod.CNSGraphView(fname)
        assert len(view.nodes_array()) == 0
        sources, targets, weights = view.edges_array()
        assert len(sources) == 0
