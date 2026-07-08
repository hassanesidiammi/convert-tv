"""Construction de l'argv ffmpeg pour la conversion vidéo (VAAPI Intel)."""

from pathlib import Path

from ..core.ffprobe import Streams


def build_ffmpeg_cmd(
    inp: Path,
    outp: Path,
    streams: Streams,
    qp: int,
    width: int,
    height: int,
    device: str,
    audio_bitrate: str,
) -> list[str]:
    """Construit l'argv ffmpeg (liste => gère espaces / caractères spéciaux)."""
    text_subs = streams.text_subs()

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        # décodage matériel VAAPI, frames gardées sur le GPU
        "-hwaccel", "vaapi",
        "-hwaccel_output_format", "vaapi",
        "-vaapi_device", device,
        "-i", str(inp),
        # progression machine-lisible sur stdout (parsée par run_with_progress)
        "-progress", "pipe:1", "-nostats",
    ]

    # --- Mapping des pistes ---
    cmd += ["-map", "0:v:0"]                       # 1re piste vidéo
    for a in streams.audio:                        # toutes les pistes audio
        cmd += ["-map", f"0:a:{a.rel}"]
    for s in text_subs:                            # uniquement les subs TEXTE
        cmd += ["-map", f"0:s:{s.rel}"]

    # Retire chapitres et pistes "data" (bin_data parasite sur vieux décodeurs).
    cmd += ["-map_chapters", "-1", "-dn"]

    # --- Vidéo : scaling GPU vers 8-bit (nv12) puis encodage H.264 VAAPI ---
    cmd += [
        "-vf", f"scale_vaapi=w={width}:h={height}:format=nv12",
        "-c:v", "h264_vaapi", "-profile:v", "high", "-level", "4.1",
        "-rc_mode", "CQP", "-qp", str(qp),
    ]

    # --- Audio : tout en AAC stéréo, langues conservées ---
    cmd += ["-c:a", "aac", "-ac", "2", "-b:a", audio_bitrate]
    for i, a in enumerate(streams.audio):
        if a.lang:
            cmd += [f"-metadata:s:a:{i}", f"language={a.lang}"]

    # --- Sous-titres internes : mov_text (uniquement si texte présent) ---
    if text_subs:
        cmd += ["-c:s", "mov_text"]
        for i, s in enumerate(text_subs):
            if s.lang:
                cmd += [f"-metadata:s:s:{i}", f"language={s.lang}"]

    cmd += ["-movflags", "+faststart", str(outp)]
    return cmd
