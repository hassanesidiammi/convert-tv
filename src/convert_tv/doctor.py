"""Sous-commande `check` : vérifie les prérequis de chaque capacité en un seul endroit."""

import argparse

from .convert.command import DEFAULT_DEVICE
from .core.prereq import check_ai, check_asr, check_ffmpeg, check_vaapi
from .core.term import KO, OK, bold


def cmd_check(args: argparse.Namespace) -> int:
    """Affiche l'état des prérequis par capacité (informatif)."""
    print(bold("convert-tv — vérification des prérequis\n"))

    capabilities = [
        ("ffmpeg / ffprobe        (toutes les commandes)", check_ffmpeg()),
        ("GPU VAAPI               (convert)", check_vaapi(args.device)),
        ("faster-whisper          (shadow --asr / transcription)", check_asr()),
        ("API Claude + clé        (learn --ai)", check_ai()),
    ]

    for label, problems in capabilities:
        if not problems:
            print(f"  {OK} {label}")
        else:
            print(f"  {KO} {label}")
            for p in problems:
                print(f"        → {p}")

    # Code de sortie : 1 seulement si le socle (ffmpeg) manque.
    return 1 if check_ffmpeg() else 0


def add_check_parser(subparsers) -> None:
    """Déclare la sous-commande `check`."""
    p = subparsers.add_parser(
        "check",
        help="vérifier les prérequis (ffmpeg, GPU, whisper, API Claude)",
        description="Vérifie, capacité par capacité, ce qui est installé et ce qui manque.",
    )
    p.add_argument("--device", default=DEFAULT_DEVICE,
                   help=f"device GPU VAAPI à tester (défaut {DEFAULT_DEVICE})")
    p.set_defaults(func=cmd_check)
