"""Airport reference and master data management.

A model-driven MDM for a new aerodrome. The canonical model in ``model/*.json``
is authoritative; the physical schema, the validation rules, the API contract
and the published glossary are all generated from it.
"""

__version__ = "1.0.0"

from . import ddl, docs, loader, model, quality, store  # noqa: F401
