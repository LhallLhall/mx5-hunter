"""Local fair-market-value model learned from every comparable RF listing in the region.

Comps = RF listings of the target trim only (Grand Touring), so trim mix can't skew the estimate:
price ~ b0 + b1*(year-2019) + b2*(miles/10k) + b3*is_manual + b4*is_2024plus (facelift)
Fit by least squares, outliers (>2.5 sd) dropped once, then refit.
"""
from . import match

MIN_COMPS = 10


def _features(l: dict, gt_keywords) -> list[float]:
    return [1.0, l["year"] - 2019, l["miles"] / 10000.0,
            1.0 if match.manual_status(l) is True else 0.0,
            1.0 if l["year"] >= 2024 else 0.0]


def _solve(X: list[list[float]], y: list[float], ridge: float = 1e-3) -> list[float]:
    n = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) + (ridge if i == j and i else 0) for j in range(n)] for i in range(n)]
    b = [sum(r[i] * yi for r, yi in zip(X, y)) for i in range(n)]
    for c in range(n):  # Gaussian elimination with partial pivoting
        p = max(range(c, n), key=lambda r: abs(A[r][c]))
        A[c], A[p], b[c], b[p] = A[p], A[c], b[p], b[c]
        if abs(A[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [a - f * ac for a, ac in zip(A[r], A[c])]
                b[r] -= f * b[c]
    return [b[i] / A[i][i] if abs(A[i][i]) > 1e-12 else 0.0 for i in range(n)]


class FairPriceModel:
    def __init__(self, comps: list[dict], gt_keywords: list[str]):
        self.gt = gt_keywords
        rows = [l for l in comps if l["price"] and l["miles"] is not None and l["year"]
                and 5000 < l["price"] < 80000 and match.is_rf(l) and match.is_gt(l, gt_keywords)]
        self.n = len(rows)
        self.coef = None
        if self.n < MIN_COMPS:
            return
        X = [_features(l, gt_keywords) for l in rows]
        y = [l["price"] for l in rows]
        coef = _solve(X, y)
        resid = [yi - sum(c * x for c, x in zip(coef, xi)) for xi, yi in zip(X, y)]
        sd = (sum(r * r for r in resid) / len(resid)) ** 0.5
        keep = [i for i, r in enumerate(resid) if abs(r) <= 2.5 * sd]
        if len(keep) >= MIN_COMPS and len(keep) < len(rows):
            coef = _solve([X[i] for i in keep], [y[i] for i in keep])
            self.n = len(keep)
        self.coef = coef

    def predict(self, l: dict) -> float | None:
        if not self.coef:
            return None
        return sum(c * x for c, x in zip(self.coef, _features(l, self.gt)))

    def describe(self) -> str:
        if not self.coef:
            return f"not enough comps ({self.n}) - value score neutral"
        b0, yr, mi, man, fl = self.coef
        sd = lambda v: f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"
        return (f"{self.n} comps | {sd(yr)}/model year, {sd(mi)}/10k mi, "
                f"manual {sd(man)}, 2024+ facelift {sd(fl)} (Grand Touring comps)")
