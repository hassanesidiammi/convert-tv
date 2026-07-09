# convert-tv

Convertit des séries TV (`.mkv` HEVC/AV1 10-bit) en `.mp4` H.264 8-bit universels,
lisibles par un vieux décodeur / une vieille TV — **et** en extrait des supports pour
**apprendre l'anglais** à partir des sous-titres déjà présents.

Accélération matérielle **VAAPI** (GPU Intel) pour la conversion. Cœur **sans aucune
dépendance** (uniquement la bibliothèque standard Python + `ffmpeg`/`ffprobe`).

## Installation

```bash
pipx install ~/projects/convert-tv
# avec l'enrichissement IA (fiches par épisode via Claude) :
pipx install "~/projects/convert-tv[ai]"
# avec la transcription audio (shadowing sans sous-titres anglais) :
pipx install "~/projects/convert-tv[asr]"
```

Prérequis : `ffmpeg` / `ffprobe`, et pour la conversion un GPU VAAPI (`/dev/dri/renderD128`).

## Sous-commandes

```
convert-tv convert  <entrée> [-o SORTIE] ...   # conversion vidéo (comportement historique)
convert-tv subs     <entrée> [-o SORTIE] ...   # sous-titres bilingues EN+FR
convert-tv learn    <entrée> [-o SORTIE] ...   # vocabulaire, paires EN↔FR, fiches IA
convert-tv shadow   <entrée> [-o SORTIE] ...   # pack de shadowing (transcrit si pas de subs EN)
convert-tv check                               # vérifier les prérequis (ffmpeg, GPU, whisper, API)
```

`convert` est **implicite** : `convert-tv ./Saison1 -o /media/TV` équivaut à
`convert-tv convert ./Saison1 -o /media/TV` (rétro-compatibilité totale).

### `convert` — conversion vidéo

```bash
convert-tv ./Saison1 -o /media/usb/TV --clean-srt
```

Sortie : H.264 High 8-bit, 16:9 forcé, audio AAC stéréo (langues conservées),
sous-titres texte en `mov_text` interne. `--clean-srt` supprime les `.srt` externes
existants et n'en recrée pas (les sous-titres restent dans le `.mp4`).

### `subs` — sous-titres bilingues

```bash
convert-tv subs "Game.of.Thrones.S04E01....mp4" -o ./bilingue --format both
```

Aligne temporellement les pistes **EN** et **FR** (timings/découpages différents gérés
par chevauchement d'intervalles) et produit un sous-titre où chaque réplique montre
l'anglais avec sa traduction française en dessous (`.srt` et/ou `.ass`).

### `learn` — supports d'apprentissage

```bash
convert-tv learn "episode.mp4" --vocab --pairs -o ./anki
convert-tv learn "episode.mp4" --ai          # + fiche IA (nécessite l'extra [ai] + clé API)
```

- **Vocabulaire** → `episode.vocab.tsv` (mot, fréquence, phrase-exemple, timecode,
  traduction FR) importable dans Anki.
- **Paires** → `episode.pairs.tsv` (`début  anglais  français`).
- **Fiche IA** → `episode.insights.md` (résumé, idiomes, niveau CECRL, points de
  grammaire), voir ci-dessous.

### `shadow` — pack de répétition orale (shadowing)

```bash
convert-tv shadow "episode.mkv" -o ./shadowing
```

Sélectionne ~18 répliques adaptées et produit un `episode.shadow.md` (timecode + anglais
+ traduction française) pour s'entraîner à la prononciation. Le texte anglais vient des
**sous-titres EN** s'ils existent, **sinon d'une transcription de l'audio anglais** via
Whisper (extra `[asr]`). Options utiles : `--count N`, `--asr` (forcer la transcription),
`--model small.en` (plus précis), `--minutes N` (limiter la durée transcrite).

### `check` — vérifier les prérequis

```bash
convert-tv check
```

Affiche, capacité par capacité, ce qui est installé et ce qui manque (ffmpeg/ffprobe,
GPU VAAPI, faster-whisper, API Claude), avec la commande d'installation à lancer.

## Enrichissement IA (optionnel)

La couche IA est **isolée** : tout le reste fonctionne sans clé ni dépendance.
Avec l'extra `[ai]` installé et `ANTHROPIC_API_KEY` défini :

```bash
convert-tv learn "episode.mp4" --ai --ai-model claude-opus-4-8
```

Sous le capot (SDK `anthropic`, sortie structurée validée) :
- **Modèle** par défaut `claude-opus-4-8` ; `--ai-model claude-sonnet-4-6` ou
  `claude-haiku-4-5` pour réduire le coût.
- **Prompt caching** : les consignes système (stables entre épisodes) sont mises en
  cache → lecture ~10× moins chère sur les épisodes suivants.
- **Batch API** : une saison entière peut être enrichie en un lot asynchrone (−50 %).

## Développement

```bash
python -m pytest            # tests unitaires (offline, sans ffmpeg réel)
python -m pytest -m integration   # tests d'intégration (ffmpeg / API réels)
```

## Licence

MIT © Hassane
