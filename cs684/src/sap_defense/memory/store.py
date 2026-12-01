"""MemoryStore implementations (Task 4, owner: Adithi). NOT IMPLEMENTED YET.

Planned:
- ``Mem0MemoryStore``: adapter over ``mem0.Memory`` with ``infer=False`` writes,
  local HuggingFace embedder (sentence-transformers/all-MiniLM-L6-v2) and local Qdrant.
  Only ALLOWed / REPAIRed claims are ever passed to ``memory.add``.
- ``InMemoryStore``: same interface, no mem0; used by unit tests and as a fallback.

Interface (frozen, see coordination/INTERFACES.md):
``add, active, quarantine, new_version, history, snapshot, search``.
"""
