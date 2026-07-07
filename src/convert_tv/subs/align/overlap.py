"""Stratégie d'alignement par chevauchement temporel (graphe biparti + union-find).

Les pistes EN et FR ont des timings et des découpages différents : appariement par
index impossible. On relie deux répliques qui se chevauchent dans le temps (avec
tolérance), puis on regroupe les composantes connexes. Gère 1↔1, 1↔N, N↔1, orphelins.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import ClassVar

from ..model import BilingualCue, Cue

DEFAULT_TOLERANCE_MS = 500      # tolère décalages / petits trous entre EN et FR
DEFAULT_MIN_OVERLAP = 0.2       # fraction minimale de recouvrement pour lier
DEFAULT_MAX_LINKS = 4           # fan-out max par réplique (garde-fou anti-chaîne)


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:            # compression de chemin
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def _score(a: Cue, b: Cue, tol: int, min_overlap: float) -> float | None:
    """Score de recouvrement (élargi de `tol`) normalisé, ou None si trop faible.

    On élargit chaque réplique de `tol` de chaque côté pour absorber les décalages,
    et on normalise par (durée de la plus courte + 2*tol) : une simple adjacence
    (recouvrement quasi nul) tombe alors sous le seuil et n'est pas liée.
    """
    lo = max(a.start - tol, b.start - tol)
    hi = min(a.end + tol, b.end + tol)
    overlap = hi - lo
    if overlap <= 0:
        return None
    denom = min(a.end - a.start, b.end - b.start) + 2 * tol
    if denom <= 0:
        return None
    ratio = overlap / denom
    return ratio if ratio >= min_overlap else None


@dataclass(slots=True)
class OverlapAligner:
    """Stratégie par défaut : chevauchement temporel des répliques."""

    name: ClassVar[str] = "overlap"

    tolerance: int = DEFAULT_TOLERANCE_MS
    min_overlap: float = DEFAULT_MIN_OVERLAP
    max_links: int = DEFAULT_MAX_LINKS
    keep_orphans: bool = True

    def align(self, en: list[Cue], fr: list[Cue]) -> list[BilingualCue]:
        tol, min_overlap, max_links = self.tolerance, self.min_overlap, self.max_links
        en = sorted(en, key=lambda c: (c.start, c.end))
        fr = sorted(fr, key=lambda c: (c.start, c.end))

        # 1) Arêtes candidates par balayage à deux pointeurs (fenêtre bornée).
        candidates: list[tuple[float, int, int]] = []
        j = 0
        for i, e in enumerate(en):
            while j < len(fr) and fr[j].end < e.start - 2 * tol:
                j += 1
            k = j
            while k < len(fr) and fr[k].start <= e.end + 2 * tol:
                s = _score(e, fr[k], tol, min_overlap)
                if s is not None:
                    candidates.append((s, i, k))
                k += 1

        # 2) Ne garder que les meilleures arêtes par nœud (borne le fan-out).
        by_en: dict[int, list[tuple[float, int]]] = defaultdict(list)
        by_fr: dict[int, list[tuple[float, int]]] = defaultdict(list)
        for s, i, k in candidates:
            by_en[i].append((s, k))
            by_fr[k].append((s, i))

        keep: set[tuple[int, int]] = set()
        for i, lst in by_en.items():
            for _, k in sorted(lst, reverse=True)[:max_links]:
                keep.add((i, k))
        for k, lst in by_fr.items():
            for _, i in sorted(lst, reverse=True)[:max_links]:
                keep.add((i, k))

        # 3) Composantes connexes via union-find.
        uf = _UnionFind()
        for i in range(len(en)):
            uf.find(("E", i))
        for k in range(len(fr)):
            uf.find(("F", k))
        for i, k in keep:
            uf.union(("E", i), ("F", k))

        # 4) Regrouper -> BilingualCue.
        groups: dict = defaultdict(lambda: {"en": [], "fr": []})
        for i in range(len(en)):
            groups[uf.find(("E", i))]["en"].append(en[i])
        for k in range(len(fr)):
            groups[uf.find(("F", k))]["fr"].append(fr[k])

        result: list[BilingualCue] = []
        for g in groups.values():
            cues = g["en"] + g["fr"]
            if not cues:
                continue
            if not self.keep_orphans and (not g["en"] or not g["fr"]):
                continue
            g["en"].sort(key=lambda c: c.start)
            g["fr"].sort(key=lambda c: c.start)
            result.append(BilingualCue(
                start=min(c.start for c in cues),
                end=max(c.end for c in cues),
                en=g["en"], fr=g["fr"],
            ))

        result.sort(key=lambda b: (b.start, b.end))
        return result
