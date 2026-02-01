"""
Services package for web application.

Contains business logic services for:
- Discovery subprocess management
- Progress monitoring
- Results querying
"""

from .discovery_runner import DiscoveryRunner

__all__ = ["DiscoveryRunner"]
