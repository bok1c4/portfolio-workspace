"""Retrieval: the structure index and the docs index in ``oc_app`` (task
T-04; R-030 to R-034, R-126, R-129, R-142; docs/design.md, ``retrieval``).

- ``structure``: Odoo's fields, read through ``fields_get`` over the models
  in scope (OQ-043).
- ``docs``: passages of Odoo 20.0's documentation at a pinned commit.
- ``index``: the entries and their vectors in Postgres with pgvector, built
  with a hash-skip and a maximum of units, stamped with the Odoo version and
  the documentation's commit.
"""
