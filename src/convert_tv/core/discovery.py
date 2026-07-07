"""Découverte des fichiers d'entrée (fichier unique ou dossier)."""

from pathlib import Path

# Extensions par défaut par usage.
CONVERT_EXTS = (".mkv",)                 # conversion : sources uniquement
MEDIA_EXTS = (".mkv", ".mp4", ".m4v")    # subs/learn : mkv sources OU mp4 déjà convertis


def collect_inputs(
    target: Path,
    recursive: bool,
    out_dir: Path,
    extensions: tuple[str, ...] = CONVERT_EXTS,
) -> list[Path]:
    """
    Liste les fichiers à traiter. `target` peut être un fichier ou un dossier.
    Exclut le dossier de sortie pour ne pas retraiter ses propres fichiers.
    La comparaison d'extension est insensible à la casse.
    """
    target = target.resolve()
    exts = tuple(e.lower() for e in extensions)

    if target.is_file():
        return [target] if target.suffix.lower() in exts else []

    if target.is_dir():
        pattern = "**/*" if recursive else "*"
        out_resolved = out_dir.resolve()
        files = [
            p for p in sorted(target.glob(pattern))
            if p.is_file()
            and p.suffix.lower() in exts
            and out_resolved not in p.resolve().parents
        ]
        return files

    return []
