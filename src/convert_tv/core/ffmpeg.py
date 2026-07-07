"""Exécution de ffmpeg avec barre de progression parsée sur stdout."""

import re
import subprocess
import sys
import tempfile

from .term import KO


def _fmt_eta(seconds: float | None) -> str:
    if seconds is None or seconds < 0 or seconds == float("inf"):
        return "--:--:--"
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def run_with_progress(cmd: list[str], duration: float, prefix: str) -> int:
    """
    Lance ffmpeg (avec `-progress pipe:1`) et affiche une ligne de progression :
        [2/10] episode   45.3%  fps=148  vitesse=8.1x  ETA=00:01:12
    Retourne le code de retour ffmpeg. stderr est capturé et affiché si erreur.
    """
    err_file = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=err_file,
        text=True, bufsize=1, encoding="utf-8", errors="replace",
    )

    pct, fps, speed = 0.0, "?", "?"
    try:
        for line in proc.stdout:
            line = line.strip()
            if "=" not in line:
                continue
            key, val = line.split("=", 1)

            if key in ("out_time_us", "out_time_ms"):  # microsecondes (legacy inclus)
                try:
                    secs = int(val) / 1_000_000
                    if duration > 0:
                        pct = min(100.0, secs / duration * 100.0)
                except ValueError:
                    pass
            elif key == "fps":
                fps = val.strip()
            elif key == "speed":
                speed = val.strip()
            elif key == "progress":
                eta = None
                m = re.match(r"([\d.]+)x", speed)
                if m and duration > 0:
                    factor = float(m.group(1))
                    if factor > 0:
                        eta = duration * (1 - pct / 100.0) / factor
                sys.stdout.write(
                    f"\r{prefix}  {pct:5.1f}%  fps={fps:<6} vitesse={speed:<7} "
                    f"ETA={_fmt_eta(eta)}   "
                )
                sys.stdout.flush()
                if val == "end":
                    break
    except KeyboardInterrupt:
        proc.terminate()
        proc.wait()
        sys.stdout.write("\n")
        raise

    proc.wait()
    sys.stdout.write("\n")

    if proc.returncode != 0:
        err_file.seek(0)
        err = err_file.read().strip()
        err_file.close()
        print(f"{KO} ffmpeg a échoué (code {proc.returncode}) :")
        for line in err.splitlines()[-12:]:
            print(f"   {line}")
        return proc.returncode

    err_file.close()
    return 0
