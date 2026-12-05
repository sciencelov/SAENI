"""Importing this module registers every tool; the active profile decides which are offered."""
import tools_av, tools_core, tools_geometry  # noqa: F401  (imported for their @tool side effect)
from registry import REGISTRY, enabled, run, schemas  # noqa: F401
