"""Orchestration de la génération de packs de shadowing (sous-commande `shadow`)."""

import argparse
from pathlib import Path

from ..core.discovery import MEDIA_EXTS, collect_inputs
from ..core.ffprobe import find_audio, find_track, probe_streams
from ..core.prereq import require_ffmpeg
from ..core.term import INFO, KO, OK, WARN, bold, print_summary
from ..subs.extract import extract_text_track
from ..subs.transcribe import DEFAULT_MODEL, transcribe_audio
from .pack import build_pack, select_lines, translate_line

OUTPUT_SUBDIR = "shadowing"


def _english_cues(inp: Path, streams, args: argparse.Namespace) -> tuple[list, str]:
    """Retourne (cues anglais, description de la source). Sous-titres EN si présents,
    sinon transcription de l'audio anglais."""
    en_sub = find_track(streams.subs, args.en)
    if en_sub is not None and not args.asr:
        return extract_text_track(inp, en_sub.rel, args.en), "sous-titres anglais"

    audio = find_audio(streams.audio, args.audio_lang)
    if audio is None:
        raise RuntimeError(f"aucune piste audio {args.audio_lang!r} à transcrire.")
    print(f"   {INFO} transcription de l'audio (whisper {args.model})… (ça peut prendre 1-3 min)")
    cues = transcribe_audio(inp, audio.rel, model=args.model, minutes=args.minutes)
    return cues, f"transcription audio (whisper {args.model})"


def _process_file(inp: Path, out_dir: Path, args: argparse.Namespace) -> str:
    stem = inp.stem
    out_path = out_dir / f"{stem}.shadow.md"
    print(f"\n{bold(inp.name)}")

    if out_path.exists() and not args.force:
        print(f"   {INFO} déjà généré, ignoré. Utilise --force pour refaire.")
        return "skip"

    try:
        streams = probe_streams(inp)
    except Exception as e:                       # noqa: BLE001
        print(f"   {KO} analyse impossible : {e}")
        return "fail"

    try:
        en_cues, source = _english_cues(inp, streams, args)
    except RuntimeError as e:
        print(f"   {KO} {e}")
        return "fail"

    if not en_cues:
        print(f"   {KO} aucun texte anglais obtenu.")
        return "fail"

    lines = select_lines(en_cues, count=args.count)
    if not lines:
        print(f"   {WARN} aucune réplique de longueur adaptée trouvée.")
        return "fail"

    # Traduction FR (facultative) : recouvrement temporel réplique par réplique.
    fr_by_id: dict[int, str] = {}
    fr_sub = find_track(streams.subs, args.fr)
    if fr_sub is not None:
        fr_cues = sorted(extract_text_track(inp, fr_sub.rel, args.fr),
                         key=lambda c: (c.start, c.end))
        for c in lines:
            fr = translate_line(c, fr_cues)
            if fr:
                fr_by_id[id(c)] = fr

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_pack(stem, source, lines, fr_by_id), encoding="utf-8")
    fr_note = "" if fr_by_id else "  (sans traduction FR : pas de piste française)"
    print(f"   {OK} shadowing -> {out_path.name}  ({len(lines)} répliques){fr_note}")
    return "ok"


def cmd_shadow(args: argparse.Namespace) -> int:
    """Point d'entrée de la sous-commande `shadow`."""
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

    print(f"{INFO} {len(files)} fichier(s)  |  sortie : {out_dir}")
    counts = {"ok": 0, "skip": 0, "fail": 0}
    for f in files:
        counts[_process_file(f, out_dir, args)] += 1

    print_summary(counts["ok"], counts["skip"], counts["fail"])
    return 1 if counts["fail"] else 0


def add_shadow_parser(subparsers) -> None:
    """Déclare la sous-commande `shadow`."""
    p = subparsers.add_parser(
        "shadow",
        help="générer un pack de shadowing (répétition orale) depuis un média",
        description="Extrait des répliques anglaises (sous-titres EN, sinon transcription "
                    "de l'audio via Whisper) pour s'entraîner à la prononciation.",
    )
    p.add_argument("input", help="fichier .mkv/.mp4 OU dossier")
    p.add_argument("-o", "--output", help=f"dossier de sortie (défaut : <entrée>/{OUTPUT_SUBDIR})")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="chercher les médias aussi dans les sous-dossiers")
    p.add_argument("--count", type=int, default=18, help="nombre de répliques (défaut 18)")
    p.add_argument("--en", default="en", help="langue de la piste sous-titre anglaise (défaut en)")
    p.add_argument("--fr", default="fr", help="langue de la piste française pour la traduction (défaut fr)")
    p.add_argument("--asr", action="store_true",
                   help="forcer la transcription audio même si des sous-titres EN existent")
    p.add_argument("--audio-lang", default="en", help="langue de la piste audio à transcrire (défaut en)")
    p.add_argument("--model", default=DEFAULT_MODEL,
                   help=f"modèle Whisper (défaut {DEFAULT_MODEL} ; ex. small.en pour + de précision)")
    p.add_argument("--minutes", type=int, default=0,
                   help="ne transcrire que les N premières minutes (défaut 0 = tout)")
    p.add_argument("--force", action="store_true", help="regénérer même si le pack existe")
    p.set_defaults(func=cmd_shadow)
