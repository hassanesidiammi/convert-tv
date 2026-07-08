"""Orchestration des supports d'apprentissage (sous-commande `learn`)."""

import argparse
from pathlib import Path

from ..core.discovery import MEDIA_EXTS, collect_inputs
from ..core.ffprobe import find_track, probe_streams
from ..core.prereq import require_ffmpeg
from ..core.term import INFO, KO, OK, WARN, bold, print_summary
from ..subs.align import (
    DEFAULT_MIN_OVERLAP,
    DEFAULT_TOLERANCE_MS,
    STRATEGIES,
    make_aligner,
)
from ..subs.extract import extract_text_track
from .ai.base import Enricher, insights_to_markdown
from .ai.noop import NoopEnricher
from .export import format_pairs, format_vocab
from .pairs import build_pairs
from .stopwords import load_stopwords
from .vocab import build_vocab

OUTPUT_SUBDIR = "apprentissage"


def _make_enricher(args: argparse.Namespace) -> Enricher:
    if not args.ai:
        return NoopEnricher()
    from .ai.claude import ClaudeEnricher       # import différé (dépendance optionnelle)
    return ClaudeEnricher(model=args.ai_model, api_key_env=args.api_key_env)


def _selection(args: argparse.Namespace) -> tuple[bool, bool]:
    """Retourne (produire_vocab, produire_pairs)."""
    if args.all or (not args.vocab and not args.pairs):
        return True, True
    return args.vocab, args.pairs


def _process_file(inp: Path, out_dir: Path, args: argparse.Namespace,
                  enricher: Enricher, do_vocab: bool, do_pairs: bool) -> str:
    stem = inp.stem
    ext = args.export
    print(f"\n{bold(inp.name)}")

    try:
        streams = probe_streams(inp)
    except Exception as e:                       # noqa: BLE001
        print(f"   {KO} analyse impossible : {e}")
        return "fail"

    en_track = find_track(streams.subs, args.en)
    if en_track is None:
        print(f"   {KO} aucune piste anglaise ({args.en!r}) : rien à apprendre.")
        return "fail"
    fr_track = find_track(streams.subs, args.fr)

    try:
        en_cues = extract_text_track(inp, en_track.rel, args.en)
        fr_cues = extract_text_track(inp, fr_track.rel, args.fr) if fr_track else []
    except RuntimeError as e:
        print(f"   {KO} extraction impossible : {e}")
        return "fail"

    bilingual = None
    if fr_cues:
        aligner = make_aligner(args.merge_strategy, tolerance=args.tolerance,
                               min_overlap=args.min_overlap)
        bilingual = aligner.align(en_cues, fr_cues)

    out_dir.mkdir(parents=True, exist_ok=True)
    produced = False
    stopwords = frozenset() if args.no_stopwords else load_stopwords()
    rows = None

    if do_vocab:
        rows = build_vocab(en_cues, stopwords, min_freq=args.min_freq,
                           top=args.top, bilingual=bilingual)
        (out_dir / f"{stem}.vocab.{ext}").write_text(
            format_vocab(rows, ext), encoding="utf-8")
        print(f"   {OK} vocabulaire -> {stem}.vocab.{ext}  ({len(rows)} mots)")
        produced = True

    if do_pairs:
        if bilingual is None:
            print(f"   {WARN} paires ignorées : pas de piste française ({args.fr!r}).")
        else:
            pairs = build_pairs(bilingual)
            (out_dir / f"{stem}.pairs.{ext}").write_text(
                format_pairs(pairs, ext), encoding="utf-8")
            print(f"   {OK} paires EN↔FR -> {stem}.pairs.{ext}  ({len(pairs)} paires)")
            produced = True

    if args.ai:
        en_text = "\n".join(c.text for c in en_cues)
        fr_text = "\n".join(c.text for c in fr_cues) if fr_cues else None
        if rows is None:                         # sinon on réutilise le vocab déjà calculé
            rows = build_vocab(en_cues, stopwords, min_freq=1, top=50, bilingual=bilingual)
        vocab_words = [r.word for r in rows[:50]]
        try:
            insights = enricher.enrich(en_text=en_text, fr_text=fr_text,
                                       vocab=vocab_words, meta={"title": stem})
        except RuntimeError as e:
            print(f"   {KO} enrichissement IA : {e}")
            return "fail"
        (out_dir / f"{stem}.insights.md").write_text(
            insights_to_markdown(insights, stem), encoding="utf-8")
        print(f"   {OK} fiche IA -> {stem}.insights.md")
        produced = True

    return "ok" if produced else "skip"


def cmd_learn(args: argparse.Namespace) -> int:
    """Point d'entrée de la sous-commande `learn`."""
    require_ffmpeg()
    target = Path(args.input).expanduser()
    if not target.exists():
        print(f"{KO} '{target}' n'existe pas.")
        return 1

    base = target if target.is_dir() else target.parent
    out_dir = Path(args.output).expanduser() if args.output else base / OUTPUT_SUBDIR
    do_vocab, do_pairs = _selection(args)

    files = collect_inputs(target, args.recursive, out_dir, MEDIA_EXTS)
    if not files:
        print(f"{WARN} Aucun média (.mkv/.mp4) à traiter dans '{target}'.")
        return 0

    try:
        enricher = _make_enricher(args)
    except RuntimeError as e:
        print(f"{KO} {e}")
        return 1

    outs = [name for name, on in (("vocabulaire", do_vocab), ("paires", do_pairs),
                                  ("fiche IA", args.ai)) if on]
    print(f"{INFO} {len(files)} fichier(s)  |  sortie : {out_dir}  |  {', '.join(outs)}")

    counts = {"ok": 0, "skip": 0, "fail": 0}
    for f in files:
        counts[_process_file(f, out_dir, args, enricher, do_vocab, do_pairs)] += 1

    print_summary(counts["ok"], counts["skip"], counts["fail"])
    return 1 if counts["fail"] else 0


def add_learn_parser(subparsers) -> None:
    """Déclare la sous-commande `learn`."""
    p = subparsers.add_parser(
        "learn",
        help="générer vocabulaire, paires EN↔FR et fiches IA pour apprendre l'anglais",
        description="Extrait des supports d'apprentissage de l'anglais depuis un média.",
    )
    p.add_argument("input", help="fichier .mkv/.mp4 OU dossier")
    p.add_argument("-o", "--output", help=f"dossier de sortie (défaut : <entrée>/{OUTPUT_SUBDIR})")
    p.add_argument("-r", "--recursive", action="store_true",
                   help="chercher les médias aussi dans les sous-dossiers")
    p.add_argument("--en", default="en", help="code langue de la piste anglaise (défaut en)")
    p.add_argument("--fr", default="fr", help="code langue de la piste française (défaut fr)")

    p.add_argument("--vocab", action="store_true", help="produire la liste de vocabulaire")
    p.add_argument("--pairs", action="store_true", help="produire les paires de phrases EN↔FR")
    p.add_argument("--all", action="store_true", help="produire tout (défaut si rien de précisé)")

    p.add_argument("--min-freq", type=int, default=2,
                   help="fréquence minimale d'un mot pour figurer dans le vocabulaire (défaut 2)")
    p.add_argument("--top", type=int, default=None, help="limiter à N mots les plus fréquents")
    p.add_argument("--no-stopwords", action="store_true",
                   help="ne pas filtrer les mots-outils (a, the, is, ...)")
    p.add_argument("--export", choices=("tsv", "csv", "json"), default="tsv",
                   help="format d'export du vocabulaire et des paires (défaut tsv, Anki)")

    p.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE_MS,
                   help=f"tolérance d'alignement en ms (défaut {DEFAULT_TOLERANCE_MS})")
    p.add_argument("--min-overlap", type=float, default=DEFAULT_MIN_OVERLAP,
                   help=f"recouvrement minimal pour lier (défaut {DEFAULT_MIN_OVERLAP})")
    p.add_argument("--merge-strategy", choices=STRATEGIES, default="overlap",
                   help="stratégie d'alignement EN/FR (défaut overlap)")

    p.add_argument("--ai", action="store_true",
                   help="générer une fiche IA (résumé, idiomes, CECRL) via l'API Claude")
    p.add_argument("--ai-model", default="claude-opus-4-8",
                   help="modèle Claude (défaut claude-opus-4-8 ; sonnet/haiku = moins cher)")
    p.add_argument("--api-key-env", default="ANTHROPIC_API_KEY",
                   help="variable d'environnement contenant la clé API (défaut ANTHROPIC_API_KEY)")
    p.set_defaults(func=cmd_learn)
