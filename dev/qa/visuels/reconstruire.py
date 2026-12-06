"""Régénère le lettrage français depuis une installation locale de Neo Junk City."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys


def main():
    base = Path(__file__).resolve().parent
    dev = base.parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jeu", nargs="?", type=Path, default=dev.parents[1],
                        help="Dossier du jeu ou dossier Neo Junk City_Data")
    source = parser.parse_args().jeu.resolve()
    if (source / "Neo Junk City_Data").is_dir():
        source /= "Neo Junk City_Data"
    if not (source / "sharedassets40.assets.resS").is_file():
        parser.error(f"Fichiers du jeu 1.b introuvables dans {source}")
    env = dict(os.environ, NJC_ART_SOURCE=str(source))
    env.pop("PYTHONOPTIMIZE", None)
    for name in ("pixels", "interface8", "enseignes", "chapitres", "militaire", "assembler"):
        print(name, flush=True)
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(base / (name + ".py"))],
                       cwd=base, env=env, check=True)
    output = dev / "credits/Pixels.bin"
    print(output, hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
