"""Orchestration de la génération de sous-titres bilingues (sous-commande `subs`)."""

import argparse
from pathlib import Path

from ..core.discovery import MEDIA_EXTS, collect_inputs
from ..core.ffprobe import find_track, probe_streams
from ..core.prereq import require_ffmpeg
from ..core.term import INFO, KO, OK, WARN, bold
from .align import (
    DEFAULT_MIN_OVERLAP,
    DEFAULT_TOLERANCE_MS,
    STRATEGIES,
    bilingual_to_cues,
    make_aligner,
)
from .ass import serialize_ass
from .extract import extract_text_track
from .srt import serialize_srt

OUTPUT_SUBDIR = "bilingue"


def _process_file(inp: Path, out_dir: Path, args: argparse.Namespace) -> str:
    """Traite un média. Retourne 'ok', 'skip' ou 'fail'."""
    stem = inp.stem
    srt_out = out_dir / f"{stem}.bilingual.srt"
    ass_out = out_dir / f"{stem}.bilingual.ass"
    print(f"\n{bold(inp.name)}")

    wants_srt = args.format in ("srt", "both")
    wants_ass = args.format in ("ass", "both")
    targets = ([srt_out] if wants_srt else []) + ([ass_out] if wants_ass else [])
    if targets and all(p.exists() for p in targets) and not args.force:
        print(f"   {INFO} déjà généré, ignoré. Utilise --force pour refaire.")
        return "skip"

    try:
        streams = probe_streams(inp)
    except Exception as e:                       # noqa: BLE001
        print(f"   {KO} analyse impossible : {e}")
        return "fail"

    en_track = find_track(streams.subs, args.en)
    fr_track = find_track(streams.subs, args.fr)
    if en_track is None or fr_track is None:
        avail = ", ".join(s.lang2 or s.lang or "?" for s in streams.text_subs()) or "aucune"
        print(f"   {KO} pistes {args.en!r}+{args.fr!r} introuvables (disponibles : {avail}).")
        return "fail"

    try:
        en_cues = extract_text_track(inp, en_track.rel, args.en)
        fr_cues = extract_text_track(inp, fr_track.rel, args.fr)
    except RuntimeError as e:
        print(f"   {KO} extraction impossible : {e}")
        return "fail"

    aligner = make_aligner(args.merge_strategy, tolerance=args.tolerance,
                           min_overlap=args.min_overlap, keep_orphans=not args.drop_orphans)
    bilingual = aligner.align(en_cues, fr_cues)

    out_dir.mkdir(parents=True, exist_ok=True)
    if wants_srt:
        srt_out.write_text(serialize_srt(bilingual_to_cues(bilingual)), encoding="utf-8")
        print(f"   {OK} bilingue -> {srt_out.name}")
    if wants_ass:
        ass_out.write_text(serialize_ass(bilingual), encoding="utf-8")
        print(f"   {OK} bilingue -> {ass_out.name}")

    print(f"   {INFO} {len(en_cues)} EN + {len(fr_cues)} FR -> {len(bilingual)} répliques alignées")
    return "ok"


def cmd_subs(args: argparse.Namespace) -> int:
    """Point d'entrée de la sous-commande `subs`."""
    require_ffmpeg()
    target = Path(args.input).expanduser()
    if not target.exists():
        print(f"{KO} '{target}' n'existe pas.")
        return 1

    base = target if target.is_dir() else target.parent
    out_dir = Path(args.output).expanduser() if args.output else base / OUTPUT_SUBDIR

    files = collect_inputs(target, args.recursive, out_dir, MEDIA_EXTS)
    if not files:
        print(f"{WARN} Aucun média (.mkv/.mp4) à traiter dans '{target}'.")
        return 0

    print(f"{INFO} {len(files)} fichier(s)  |  sortie : {out_dir}  |  format : {args.format}")
    counts = {"ok": 0, "skip": 0, "fail": 0}
    for f in files:
        counts[_process_file(f, out_dir, args)] += 1

    print(f"\n{bold('Terminé.')}  {OK} {counts['ok']}  {INFO} {counts['skip']} ignoré(s)  "
          f"{KO} {counts['fail']} échec(s)")
    return 1 if counts["fail"] else 0


def add_subs_parser(subparsers) -> None:
    """Déclare la sous-commande `subs`."""
    p = subparsers.add_parser(
        "subs",
        help="générer des sous-titres bilingues (EN+FR alignés) depuis un média",
        description="Aligne les pistes EN et FR d'un .mkv/.mp4 en sous-titres bilingues.",
    )
    p.add_argument("input", help="fichier .mkv/.mp4 OU dossier")
    p.add_argument("-o", "--output", help=f"dossier de sortie (défaut : <entrée>/{OUTPUT_SUBDIR})")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="chercher les médias aussi dans les sous-dossiers")
    p.add_argument("--en", default="en", help="code langue de la piste anglaise (défaut en)")
    p.add_argument("--fr", default="fr", help="code langue de la piste française (défaut fr)")
    p.add_argument("--format", choices=("srt", "ass", "both"), default="srt",
                   help="format de sortie (défaut srt)")
    p.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_MS,
                   help=f"tolérance d'alignement en ms (défaut {DEFAULT_TOLERANCE_MS})")
    p.add_argument("--min-overlap", type=float, default=DEFAULT_MIN_OVERLAP,
                   help=f"recouvrement minimal pour lier (défaut {DEFAULT_MIN_OVERLAP})")
    p.add_argument("--merge-strategy", choices=STRATEGIES, default="overlap",
                   help="stratégie d'alignement EN/FR (défaut overlap)")
    p.add_argument("--drop-orphans", action="store_true",
                   help="ignorer les répliques présentes dans une seule langue")
    p.add_argument("--force", action="store_true", help="regénérer même si la sortie existe")
    p.set_defaults(func=cmd_subs)
