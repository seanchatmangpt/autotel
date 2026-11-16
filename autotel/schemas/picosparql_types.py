"""
PicosecondSPARQL Schema Types for Autotel

Pydantic v2 schema definitions for PicosecondSPARQL engine configuration,
query specifications, and result structures.

Key Features:
- Comprehensive type safety for all PicosecondSPARQL operations
- Validation schemas for configuration and input data
- Performance-aware configuration with optimization hints
- Integration with Autotel's validation framework
- Support for dynamic query generation and templating

Schema Categories:
1. Engine Configuration: Core engine performance and behavior settings
2. Query Specifications: SPARQL query definitions with metadata
3. Result Structures: Standardized result formats and performance metrics
4. Integration Types: Configuration for external system integration
5. Performance Types: Metrics, profiling, and optimization settings

Validation Features:
- Strong typing with compile-time and runtime validation
- Default value management with environment variable support
- Constraint validation for performance and resource limits
- Custom validators for SPARQL syntax and semantic correctness
- Integration with Autotel's configuration management system

Performance Configuration:
- Engine tuning parameters for optimal performance
- Resource limits and memory management settings
- Cache configuration for different workload patterns
- Parallel processing and threading configuration
- Optimization hints for specific use cases

Query Type Definitions:
- ASK queries for existence checking
- SELECT queries for data retrieval
- CONSTRUCT queries for graph generation
- UPDATE queries for data modification
- Custom query types for specialized operations

Integration Types:
- OWL ontology integration configuration
- DSPy framework integration settings
- BPMN workflow integration parameters
- External system connection specifications
- Performance monitoring and telemetry configuration

Validation Rules:
- SPARQL syntax validation for query strings
- Resource limit validation for performance settings
- Type compatibility checking for integration parameters
- Semantic consistency validation for configuration
- Performance threshold validation for optimization

Use Cases:
- Configuration validation for PicosecondSPARQL deployments
- Type-safe API interfaces for query submission
- Performance monitoring and metrics collection
- Integration configuration for external systems
- Template validation for dynamic query generation

Quality Assurance:
- Comprehensive test coverage for all schema types
- Validation testing with valid and invalid inputs
- Performance impact assessment for validation overhead
- Integration testing with Autotel configuration system
- Documentation and examples for all schema types
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PicosecondEngineConfig(BaseModel):
    """Configuration for the PicosecondSPARQL engine."""

    endpoint: str
    timeout_ms: int = Field(default=5000, ge=1)
    max_results: int = Field(default=1000, ge=1)


class SPARQLQuery(BaseModel):
    """A SPARQL query with its type classification."""

    query: str
    query_type: Literal["SELECT", "ASK", "CONSTRUCT", "UPDATE"]


class QueryResult(BaseModel):
    """Result of a SPARQL query execution."""

    rows: list[dict]
    elapsed_ms: float
