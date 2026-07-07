"""Vérifications d'environnement (ffmpeg/ffprobe, GPU VAAPI)."""

import os
import shutil
import sys

from .term import KO


def check_ffmpeg() -> list[str]:
    """Retourne la liste des problèmes liés à ffmpeg/ffprobe (vide si tout va bien)."""
    problems = []
    if shutil.which("ffmpeg") is None:
        problems.append("ffmpeg introuvable. Installe-le :  sudo apt install ffmpeg")
    if shutil.which("ffprobe") is None:
        problems.append("ffprobe introuvable (fourni avec ffmpeg).")
    return problems


def check_vaapi(device: str) -> list[str]:
    """Retourne la liste des problèmes liés au device GPU VAAPI (vide si OK)."""
    problems = []
    if not os.path.exists(device):
        problems.append(
            f"Device GPU '{device}' introuvable.\n"
            f"   Vérifie le pilote Intel (intel-media-va-driver) et le matériel."
        )
    elif not os.access(device, os.R_OK | os.W_OK):
        problems.append(
            f"Device GPU '{device}' présent mais inaccessible (droits).\n"
            f'   Essaie :  sudo usermod -aG render "$USER"   puis reconnecte-toi.'
        )
    return problems


def check_prerequisites(device: str) -> None:
    """Conversion : ffmpeg + GPU requis. Quitte le programme si un prérequis manque."""
    problems = check_ffmpeg() + check_vaapi(device)
    if problems:
        print(f"{KO} Prérequis manquants :\n")
        for p in problems:
            print(f"   - {p}")
        sys.exit(1)


def require_ffmpeg() -> None:
    """subs/learn : seuls ffmpeg/ffprobe sont requis (pas de GPU). Quitte si absent."""
    problems = check_ffmpeg()
    if problems:
        print(f"{KO} Prérequis manquants :\n")
        for p in problems:
            print(f"   - {p}")
        sys.exit(1)
