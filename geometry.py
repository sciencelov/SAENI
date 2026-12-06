"""Curvature of a (pseudo-)Riemannian metric, computed symbolically with SymPy.

Given coordinates x^i and a metric g_ij(x), this computes, in order:
    Christoffel symbols  Gamma^k_ij   (how basis vectors change from point to point)
    Riemann tensor       R^r_smn      (the full curvature)
    Ricci tensor         Ric_sn       (a contraction of Riemann)
    scalar curvature     R            (the contraction of Ricci with the inverse metric)

Conventions:
    R^r_{s m n} = d_m G^r_{n s} - d_n G^r_{m s} + G^r_{m l} G^l_{n s} - G^r_{n l} G^l_{m s}
    Ric_{s n}   = R^r_{s r n},      R = g^{s n} Ric_{s n}
"""
import sympy as sp


def _s(e):
    """Simplify an expression (trig identities first, then general simplification)."""
    return sp.simplify(sp.trigsimp(e))


def _parse(coords, metric):
    """Turn names and strings into SymPy objects and validate the metric.

    Only the coordinate names are guaranteed to be symbols; any other letter (like M in the
    Schwarzschild metric) becomes a free symbol automatically.
    """
    xs = sp.symbols(coords)
    local_names = {str(x): x for x in xs}      # so "theta" in a string means THIS symbol
    n = len(xs)
    if len(metric) != n or any(len(row) != n for row in metric):
        raise ValueError(f"metric must be {n}x{n} for coords {coords}")
    g = sp.Matrix(n, n, lambda i, j: sp.sympify(str(metric[i][j]), locals=local_names))
    if g != g.T:
        raise ValueError("metric must be symmetric")
    return xs, g


def curvature(coords: list, metric: list) -> dict:
    """Compute all curvature quantities; returns a dict of SymPy objects."""
    xs, g = _parse(coords, metric)
    n = len(xs)
    ginv = g.inv().applyfunc(_s)

    # Step 1 - Christoffel symbols of the Levi-Civita connection:
    #   Gamma^k_ij = 1/2 g^{kl} (d_i g_lj + d_j g_li - d_l g_ij)
    G = [[[_s(sum(
            ginv[k, l] * (sp.diff(g[l, j], xs[i]) + sp.diff(g[l, i], xs[j])
                          - sp.diff(g[i, j], xs[l])) for l in range(n)) / 2)
           for j in range(n)] for i in range(n)] for k in range(n)]

    def riem(r, s, m, v):
        """One Riemann component R^r_{s m v}, from derivatives and products of Christoffels."""
        e = sp.diff(G[r][v][s], xs[m]) - sp.diff(G[r][m][s], xs[v])
        e += sum(G[r][m][l] * G[l][v][s] - G[r][v][l] * G[l][m][s] for l in range(n))
        return _s(e)

    # Step 2 - Riemann tensor. It is antisymmetric in the last two indices, so we only
    # compute m < v and store the nonzero entries.
    R = {}
    for r in range(n):
        for s in range(n):
            for m in range(n):
                for v in range(m + 1, n):
                    val = riem(r, s, m, v)
                    if val != 0:
                        R[(r, s, m, v)] = val

    # Step 3 - Ricci tensor: contract the upper index with the third one.
    # For r > v the stored component is R^r_{s v r}, and R^r_{s r v} = -R^r_{s v r}.
    ric = sp.Matrix(n, n, lambda s, v: _s(
        sum(R.get((r, s, r, v), -R.get((r, s, v, r), 0) if r > v else 0) for r in range(n))))

    # Step 4 - scalar curvature: contract Ricci with the inverse metric.
    scalar = _s(sum(ginv[s, v] * ric[s, v] for s in range(n) for v in range(n)))

    return {"christoffel": G, "riemann": R, "ricci": ric, "scalar": scalar, "coords": xs}


def report(coords: list, metric: list) -> str:
    """Human-readable text of curvature(): only the nonzero components are listed."""
    res = curvature(coords, metric)
    xs, n = res["coords"], len(res["coords"])
    out = ["Christoffel symbols (nonzero), Gamma^k_{ij}:"]
    for k in range(n):
        for i in range(n):
            for j in range(i, n):          # symmetric in (i, j): list each pair once
                v = res["christoffel"][k][i][j]
                if v != 0:
                    out.append(f"  Gamma^{xs[k]}_{{{xs[i]}{xs[j]}}} = {v}")
    out.append("Riemann (nonzero, m<n), R^r_{s m n}:")
    for (r, s, m, v), val in res["riemann"].items():
        out.append(f"  R^{xs[r]}_{{{xs[s]}{xs[m]}{xs[v]}}} = {val}")
    out.append("Ricci tensor (nonzero):")
    for s in range(n):
        for v in range(s, n):
            if res["ricci"][s, v] != 0:
                out.append(f"  Ric_{{{xs[s]}{xs[v]}}} = {res['ricci'][s, v]}")
    out.append(f"Scalar curvature: {res['scalar']}")
    return "\n".join(out)
