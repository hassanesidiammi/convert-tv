"""Point d'entrée en ligne de commande : dispatch des sous-commandes.

Rétro-compatibilité : `convert-tv <dossier> -o ...` (sans sous-commande) est traité
comme `convert-tv convert <dossier> -o ...`. La conversion reste l'usage par défaut.
"""

import argparse
import sys

from . import __version__

_SUBCOMMANDS = {"convert", "subs", "learn", "shadow", "check"}
_PASSTHROUGH = {"-h", "--help", "--version"}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="convert-tv",
        description="Convertir des séries en .mp4 lisibles par une vieille TV, "
                    "et en extraire des supports d'apprentissage de l'anglais.",
        epilog="Exemples :\n"
               "  convert-tv ./Saison1 -o /media/usb/TV        # conversion (implicite)\n"
               "  convert-tv subs episode.mp4 --format both\n"
               "  convert-tv learn episode.mp4 --vocab --pairs\n"
               "  convert-tv shadow episode.mkv                # pack de shadowing (transcrit si besoin)\n"
               "  convert-tv check                             # vérifier les prérequis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"convert-tv {__version__}")
    subparsers = parser.add_subparsers(dest="command",
                                       metavar="{convert,subs,learn,shadow,check}")

    # Import différé : garde le démarrage rapide et découple les sous-commandes.
    from .convert.command import add_convert_parser
    from .doctor import add_check_parser
    from .learn.command import add_learn_parser
    from .shadow.command import add_shadow_parser
    from .subs.command import add_subs_parser

    add_convert_parser(subparsers)
    add_subs_parser(subparsers)
    add_learn_parser(subparsers)
    add_shadow_parser(subparsers)
    add_check_parser(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    # Shim rétro-compat : si le 1er argument n'est ni une sous-commande connue ni une
    # option globale, on suppose l'ancien usage et on insère `convert` en tête.
    if argv and argv[0] not in _SUBCOMMANDS and argv[0] not in _PASSTHROUGH:
        argv.insert(0, "convert")

    parser = _build_parser()
    args = parser.parse_args(argv)

    if not getattr(args, "func", None):
        parser.print_help()
        return 0

    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
