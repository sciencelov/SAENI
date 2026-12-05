"""Atlas's maths toolbox. The actual computation lives in geometry.py."""
import geometry
from registry import tool


@tool("Symbolic curvature of a metric: Christoffel symbols, Riemann, Ricci, scalar. "
      "coords: coordinate names. metric: n x n nested list of strings parsable by SymPy.",
      {"coords": {"type": "array", "items": {"type": "string"}},
       "metric": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}})
def curvature(coords, metric):
    """Example: coords ["theta","phi"], metric [["1","0"],["0","sin(theta)**2"]] (the round sphere)."""
    return geometry.report(coords, metric)
