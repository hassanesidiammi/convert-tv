"""Orchestration de la conversion vidéo (sous-commande `convert`)."""

import argparse
import sys
from pathlib import Path

from ..core.discovery import CONVERT_EXTS, collect_inputs
from ..core.ffmpeg import run_with_progress
from ..core.ffprobe import get_duration, probe_streams
from ..core.prereq import check_prerequisites
from ..core.term import INFO, KO, OK, WARN, bold
from ..subs.extract import extract_external_subs
from .builder import build_ffmpeg_cmd
from .report import describe_streams

DEFAULT_DEVICE = "/dev/dri/renderD128"   # GPU Intel (rendu sans tête)
DEFAULT_QP = 22                          # qualité (plus petit = meilleur/plus gros)
DEFAULT_HEIGHT = 1080                    # 1080 ou 720
DEFAULT_AUDIO_BITRATE = "192k"
OUTPUT_SUBDIR = "converti"               # sous-dossier de sortie par défaut


def _convert_file(inp: Path, out_dir: Path, args: argparse.Namespace,
                  index: int, total: int) -> str:
    """Convertit un fichier. Retourne 'ok', 'skip' ou 'fail'."""
    out_path = out_dir / (inp.stem + ".mp4")
    prefix = f"[{index}/{total}] {inp.stem[:40]}"

    print(f"\n{bold(f'[{index}/{total}]')} {inp.name}")

    if out_path.exists() and not args.force:
        print(f"   {INFO} déjà converti, ignoré ({out_path.name}). Utilise --force pour refaire.")
        return "skip"

    try:
        streams = probe_streams(inp)
    except Exception as e:                       # noqa: BLE001 (message utilisateur)
        print(f"   {KO} analyse impossible : {e}")
        return "fail"

    if not streams.video:
        print(f"   {KO} aucune piste vidéo trouvée, fichier ignoré.")
        return "fail"

    describe_streams(streams, external_srt=not args.no_external_srt)
    duration = get_duration(inp)

    cmd = build_ffmpeg_cmd(inp, out_path, streams, args.qp, args.width, args.height,
                           args.device, args.audio_bitrate)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        rc = run_with_progress(cmd, duration, prefix)
    except KeyboardInterrupt:
        out_path.unlink(missing_ok=True)
        print(f"\n{WARN} Interrompu. Fichier partiel supprimé.")
        raise

    if rc != 0:
        out_path.unlink(missing_ok=True)         # évite un .mp4 incomplet pris pour « fait »
        return "fail"

    print(f"   {OK} vidéo -> {out_path.name}")

    if not args.no_external_srt:
        extract_external_subs(inp, streams.text_subs(), inp.stem, out_dir)

    return "ok"


def cmd_convert(args: argparse.Namespace) -> int:
    """Point d'entrée de la sous-commande `convert`."""
    # --clean-srt implique de ne pas regénérer de .srt.
    if args.clean_srt:
        args.no_external_srt = True

    check_prerequisites(args.device)

    # Largeur forcée en 16:9 (corrige les sources 1880x1080). 1080->1920, 720->1280.
    args.width = args.height * 16 // 9
    if args.width % 2:                           # h264 exige des dimensions paires
        args.width += 1

    target = Path(args.input).expanduser()
    if not target.exists():
        print(f"{KO} '{target}' n'existe pas.")
        return 1

    if args.output:
        out_dir = Path(args.output).expanduser()
    else:
        base = target if target.is_dir() else target.parent
        out_dir = base / OUTPUT_SUBDIR

    # Nettoyage des .srt existants du dossier de sortie (option --clean-srt).
    if args.clean_srt and out_dir.exists():
        removed = 0
        for srt in sorted(out_dir.glob("*.srt")):
            try:
                srt.unlink()
                removed += 1
            except OSError as e:
                print(f"{WARN} impossible de supprimer {srt.name} : {e}")
        print(f"{INFO} nettoyage srt : {removed} fichier(s) .srt supprimé(s) dans {out_dir}")

    files = collect_inputs(target, args.recursive, out_dir, CONVERT_EXTS)
    if not files:
        print(f"{WARN} Aucun fichier .mkv à convertir dans '{target}'.")
        return 0

    total = len(files)
    print(f"{INFO} {total} fichier(s) à traiter  |  sortie : {out_dir}")
    print(f"{INFO} cible : {args.width}x{args.height}  H.264 High  qp={args.qp}  "
          f"audio AAC {args.audio_bitrate}")

    counts = {"ok": 0, "skip": 0, "fail": 0}
    try:
        for i, f in enumerate(files, 1):
            counts[_convert_file(f, out_dir, args, i, total)] += 1
    except KeyboardInterrupt:
        print(f"\n{WARN} Arrêt demandé par l'utilisateur.")

    print(f"\n{bold('Terminé.')}  {OK} {counts['ok']} converti(s)  "
          f"{INFO} {counts['skip']} ignoré(s)  {KO} {counts['fail']} échec(s)")
    return 1 if counts["fail"] else 0


def add_convert_parser(subparsers) -> None:
    """Déclare la sous-commande `convert` (et ses options historiques)."""
    p = subparsers.add_parser(
        "convert",
        help="convertir des .mkv en .mp4 H.264 lisibles par une vieille TV (VAAPI)",
        description="Convertit des .mkv (HEVC/AV1 10-bit) en .mp4 H.264 8-bit (VAAPI Intel).",
    )
    p.add_argument("input", help="fichier .mkv OU dossier contenant des .mkv")
    p.add_argument("-o", "--output",
                   help=f"dossier de sortie (défaut : <entrée>/{OUTPUT_SUBDIR})")
    p.add_argument("--qp", type=int, default=DEFAULT_QP,
                   help=f"qualité, plus petit = mieux/plus gros (défaut {DEFAULT_QP})")
    p.add_argument("--height", type=int, default=DEFAULT_HEIGHT,
                   help=f"hauteur cible, 1080 ou 720 (défaut {DEFAULT_HEIGHT})")
    p.add_argument("--device", default=DEFAULT_DEVICE,
                   help=f"device GPU VAAPI (défaut {DEFAULT_DEVICE})")
    p.add_argument("--audio-bitrate", default=DEFAULT_AUDIO_BITRATE,
                   help=f"débit audio AAC (défaut {DEFAULT_AUDIO_BITRATE})")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="chercher les .mkv aussi dans les sous-dossiers")
    p.add_argument("--force", action="store_true",
                   help="reconvertir même si le .mp4 existe déjà")
    p.add_argument("--no-external-srt", action="store_true",
                   help="ne pas extraire les sous-titres en .srt externes")
    p.add_argument("--clean-srt", action="store_true",
                   help="supprimer les .srt existants du dossier de sortie (et ne pas en recréer)")
    p.set_defaults(func=cmd_convert)
