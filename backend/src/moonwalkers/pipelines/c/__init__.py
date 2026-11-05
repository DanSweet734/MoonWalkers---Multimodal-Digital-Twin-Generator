"""Pipeline C: layout drawings + schematics (owner: Shankar Kiran Ragavender).

Version 0.1.0 reads a machine's parts lists from its manual (``pipeline.py``). The PoC's fixture,
``haas_ha5c.stub.json``, stays here for the tests (``stub_pipelines()``, decision 0021).
"""

from ..base import Pipeline
from .pipeline import PartsListPipeline


def create_pipeline() -> Pipeline:
    return PartsListPipeline()
