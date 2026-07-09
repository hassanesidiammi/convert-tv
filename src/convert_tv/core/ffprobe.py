"""Analyse des pistes d'un fichier média via ffprobe (sortie JSON)."""

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .langs import TEXT_SUB_CODECS, to_lang2


@dataclass(slots=True)
class Stream:
    rel: int              # index *relatif* au type (pour -map 0:a:N / 0:s:N)
    codec: str
    lang: str | None


@dataclass(slots=True)
class VideoStream(Stream):
    pass


@dataclass(slots=True)
class AudioStream(Stream):
    channels: int | None = None


@dataclass(slots=True)
class SubtitleStream(Stream):
    is_text: bool = False
    lang2: str | None = None


@dataclass(slots=True)
class Streams:
    video: list[VideoStream] = field(default_factory=list)
    audio: list[AudioStream] = field(default_factory=list)
    subs: list[SubtitleStream] = field(default_factory=list)

    def text_subs(self) -> list[SubtitleStream]:
        return [s for s in self.subs if s.is_text]


def probe_streams(path: Path | str) -> Streams:
    """Retourne les pistes (video/audio/subtitle) d'un fichier, avec index relatifs."""
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "ffprobe a échoué")

    return parse_probe_json(res.stdout or "{}")


def parse_probe_json(raw: str) -> Streams:
    """Convertit la sortie JSON de `ffprobe -show_streams` en `Streams` (testable seul)."""
    data = json.loads(raw or "{}")
    streams = Streams()
    idx = {"video": 0, "audio": 0, "subtitle": 0}

    for s in data.get("streams", []):
        ctype = s.get("codec_type")
        if ctype not in idx:
            continue
        rel = idx[ctype]
        idx[ctype] += 1

        tags = s.get("tags", {}) or {}
        lang = tags.get("language") or tags.get("LANGUAGE")
        lang = lang if lang and lang.lower() != "und" else None
        codec = s.get("codec_name", "")

        if ctype == "video":
            streams.video.append(VideoStream(rel=rel, codec=codec, lang=lang))
        elif ctype == "audio":
            streams.audio.append(
                AudioStream(rel=rel, codec=codec, lang=lang, channels=s.get("channels"))
            )
        elif ctype == "subtitle":
            streams.subs.append(
                SubtitleStream(rel=rel, codec=codec, lang=lang,
                               is_text=codec in TEXT_SUB_CODECS, lang2=to_lang2(lang))
            )

    return streams


def get_duration(path: Path | str) -> float:
    """Durée en secondes (0.0 si inconnue) — sert au pourcentage de progression."""
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(res.stdout.strip())
    except (ValueError, AttributeError):
        return 0.0


def find_track(subs: list[SubtitleStream], lang2: str) -> SubtitleStream | None:
    """Première piste sous-titre TEXTE dont la langue (2 lettres) correspond."""
    for s in subs:
        if s.is_text and s.lang2 == lang2:
            return s
    return None


def find_audio(audio: list[AudioStream], lang2: str) -> AudioStream | None:
    """Première piste audio dont la langue (réduite en 2 lettres) correspond."""
    for a in audio:
        if to_lang2(a.lang) == lang2:
            return a
    return None
