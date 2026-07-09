"""Transcription d'une piste audio en `Cue` via faster-whisper (dépendance optionnelle).

Import PARESSEUX de `faster_whisper` : ce module ne charge le moteur que si on
transcrit réellement (sous-commande `shadow` sans sous-titres anglais), et échoue
proprement si le paquet n'est pas installé.
"""

import os
import subprocess
import tempfile
from pathlib import Path

from .model import Cue

DEFAULT_MODEL = "base.en"        # rapide et suffisant pour de l'audio clair ; sinon "small.en"


def transcribe_audio(
    path: Path,
    audio_rel: int,
    model: str = DEFAULT_MODEL,
    language: str = "en",
    minutes: int = 0,
    lang_tag: str = "en",
) -> list[Cue]:
    """Transcrit la piste audio d'index relatif `audio_rel` en liste de `Cue`.

    `minutes > 0` limite la transcription aux N premières minutes (plus rapide).
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise RuntimeError(
            'La transcription nécessite faster-whisper. '
            'Installe :  pipx install "convert-tv[asr]"  (ou  pip install faster-whisper).'
        ) from e

    # 1) Extraire l'audio en WAV mono 16 kHz (format attendu par les modèles Whisper).
    fd, wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(path),
           "-map", f"0:a:{audio_rel}", "-ac", "1", "-ar", "16000"]
    if minutes > 0:
        cmd += ["-t", str(minutes * 60)]
    cmd += [wav]

    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or "extraction audio échouée")

        # 2) Transcrire (CPU, int8 : rapide et léger).
        engine = WhisperModel(model, device="cpu", compute_type="int8")
        segments, _ = engine.transcribe(
            wav, language=language, vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
        )
        cues: list[Cue] = []
        for s in segments:                       # générateur : la transcription se fait ici
            text = s.text.strip()
            if text:
                cues.append(Cue(start=int(s.start * 1000), end=int(s.end * 1000),
                                text=text, lang=lang_tag))
        return cues
    finally:
        try:
            os.unlink(wav)
        except OSError:
            pass
