"""Checks the curvature code against known answers: sphere (R=2), hyperbolic plane (R=-2),
Schwarzschild (Ricci-flat). If these pass, the sign conventions and index handling are right."""
import sympy as sp
from geometry import curvature, report


def test_sphere():
    r = curvature(["theta", "phi"], [["1", "0"], ["0", "sin(theta)**2"]])
    assert sp.simplify(r["scalar"] - 2) == 0


def test_hyperbolic_plane():
    r = curvature(["x", "y"], [["1/y**2", "0"], ["0", "1/y**2"]])
    assert sp.simplify(r["scalar"] + 2) == 0


def test_schwarzschild_is_ricci_flat():
    f = "(1-2*M/r)"
    r = curvature(["t", "r", "theta", "phi"], [
        [f"-{f}", "0", "0", "0"], ["0", f"1/{f}", "0", "0"],
        ["0", "0", "r**2", "0"], ["0", "0", "0", "r**2*sin(theta)**2"]])
    assert all(sp.simplify(e) == 0 for e in r["ricci"])


if __name__ == "__main__":
    test_sphere(); test_hyperbolic_plane(); test_schwarzschild_is_ricci_flat()
    print(report(["theta", "phi"], [["1", "0"], ["0", "sin(theta)**2"]]))
    print("ok")
