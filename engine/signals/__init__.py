"""One module per signal family (step 2 of the build order — CLAUDE.md).

Importing this package registers every signal. Any entrypoint that calls
`engine.analyze.analyze` must `import engine.signals` first, or the registry is empty
and every message scores as "sûr". The fixture harness and tests do this via
tests/conftest.py.
"""
from engine.signals import sender, structural, text

__all__ = ["sender", "structural", "text"]
