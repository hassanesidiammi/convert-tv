"""Petits marqueurs visuels pour le terminal (sans dépendance externe)."""

import sys

_COLOR = sys.stdout.isatty()


def _c(code: str, symbol: str) -> str:
    return f"\033[{code}m{symbol}\033[0m" if _COLOR else symbol


OK = _c("32", "✓")
KO = _c("31", "✗")
INFO = _c("36", "•")
WARN = _c("33", "!")


def bold(text: str) -> str:
    return f"\033[1m{text}\033[0m" if _COLOR else text


def print_summary(ok: int, skipped: int, failed: int, ok_suffix: str = "") -> None:
    """Ligne de fin commune : « Terminé.  ✓ N …  • N ignoré(s)  ✗ N échec(s) »."""
    suffix = f" {ok_suffix}" if ok_suffix else ""
    print(f"\n{bold('Terminé.')}  {OK} {ok}{suffix}  "
          f"{INFO} {skipped} ignoré(s)  {KO} {failed} échec(s)")
