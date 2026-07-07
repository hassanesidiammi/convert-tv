"""Tokenisation anglaise + lemmatisation légère par règles (zéro dépendance).

La lemmatisation est heuristique (pluriels, -ing, -ed) : suffisante pour
regrouper les fréquences de vocabulaire, pas un vrai lemmatiseur linguistique.
"""

import re

_TOKEN_RE = re.compile(r"[a-zA-Z]+(?:'[a-z]+)?")


def tokenize(text: str) -> list[str]:
    """Découpe un texte en mots minuscules (gère les apostrophes : don't, it's)."""
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def lemmatize(word: str) -> str:
    """Ramène approximativement un mot à sa forme de base."""
    w = word
    # Contraction possessive : dog's -> dog
    if w.endswith("'s"):
        w = w[:-2]

    if len(w) <= 3:
        return w

    # Gérondif / participe présent
    if w.endswith("ing") and len(w) > 5:
        base = w[:-3]
        if len(base) >= 3 and base[-1] == base[-2]:   # running -> run
            base = base[:-1]
        return base

    # Prétérit / participe passé
    if w.endswith("ied") and len(w) > 4:              # tried -> try
        return w[:-3] + "y"
    if w.endswith("ed") and len(w) > 4:
        base = w[:-2]
        if len(base) >= 3 and base[-1] == base[-2]:   # stopped -> stop
            base = base[:-1]
        return base

    # Pluriels
    if w.endswith("ies") and len(w) > 4:              # bodies -> body
        return w[:-3] + "y"
    if w.endswith(("ches", "shes", "xes", "sses", "zzes")):
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]

    return w
