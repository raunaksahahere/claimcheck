"""BM25 retrieval over source sentences."""
from __future__ import annotations

import math
from collections import Counter

from .text import content_stems


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(content_stems(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df: Counter = Counter()
        for c in self.tf:
            df.update(c.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = content_stems(query)
        out = []
        for i, c in enumerate(self.tf):
            s = 0.0
            for t in q:
                if t in c:
                    f = c[t]
                    denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / (self.avg or 1))
                    s += self.idf[t] * f * (self.k1 + 1) / denom
            out.append(s)
        return out

    def top(self, query: str, k: int = 3) -> list[tuple[int, float]]:
        sc = self.scores(query)
        ranked = sorted(range(len(sc)), key=lambda i: -sc[i])
        return [(i, sc[i]) for i in ranked[:k] if sc[i] > 0]
