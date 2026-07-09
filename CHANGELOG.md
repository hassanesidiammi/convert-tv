# Changelog

Toutes les modifications notables de ce projet sont documentées ici.
Le format s'inspire de [Keep a Changelog](https://keepachangelog.com/fr/).

## [0.2.0] — non publié

Refonte du script mono-fichier `convert-tv` en package Python à sous-commandes.

### Ajouté
- Sous-commande `shadow` : pack de **shadowing** (répétition orale) — sélectionne des
  répliques et sort un `.shadow.md` (timecode + anglais + traduction FR). Le texte anglais
  provient des sous-titres EN, ou d'une **transcription de l'audio** via Whisper
  (dépendance optionnelle `faster-whisper`, extra `[asr]`) quand aucun sous-titre EN n'existe.
- Sous-commande `check` : vérifie les prérequis de chaque capacité (ffmpeg, GPU VAAPI,
  faster-whisper, API Claude) en un seul endroit.
- Sous-commande `subs` : génération de sous-titres **bilingues** (EN + FR alignés)
  à partir des pistes déjà présentes dans un `.mkv`/`.mp4`. Sortie `.srt` et/ou `.ass`.
- Sous-commande `learn` : supports d'apprentissage de l'anglais
  - liste de **vocabulaire** (fréquences, phrase-exemple, timecode) exportable Anki (TSV) ;
  - **paires de phrases** EN↔FR alignées ;
  - **fiches IA** optionnelles par épisode (résumé, idiomes, niveau CECRL, grammaire)
    via l'API Claude (`--ai`, dépendance optionnelle `anthropic`).
- Rétro-compatibilité : `convert-tv <dossier> -o ...` continue de convertir comme avant
  (la sous-commande `convert` est implicite).

### Conservé
- Toute la conversion vidéo VAAPI d'origine, y compris le flag `--clean-srt`.
