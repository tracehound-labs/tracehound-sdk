"""
🐕 Tracehound Data Models

This module contains all public data models (schemas) used by the Tracehound SDK.
These models are considered part of the public API and will maintain backward
compatibility within major versions.

Public Schema Guarantee:
    The models in this package follow semantic versioning:
    - Patch versions (0.1.x): Bug fixes only, no schema changes
    - Minor versions (0.x.0): New optional fields may be added
    - Major versions (x.0.0): Breaking schema changes possible

Available Models:
    - NormalizedPosition: Whale position data
    - PositionSide: Position direction (LONG/SHORT)
    - AccountAggregate: Account statistics
    - TimeInterval: Time intervals for queries
    - SortOrder: Sort order for queries
"""

from tracehound.models.account import AccountAggregate
from tracehound.models.common import SortOrder, TimeInterval
from tracehound.models.position import NormalizedPosition, PositionSide

__all__ = [
    "NormalizedPosition",
    "PositionSide",
    "AccountAggregate",
    "TimeInterval",
    "SortOrder",
]
