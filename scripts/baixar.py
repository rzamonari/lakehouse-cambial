"""Baixa a exportação de 2025 via CLI e valida antes de substituir o snapshot."""

from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess
import shutil
from scripts.auditar import ROOT, TABELAS, auditar


def baixar():
    with TemporaryDirectory() as pasta:
        base = Path(pasta)
        for nome in TABELAS:
            url = f"dbfs:/Volumes/pleno_cambio/gold/portfolio/2025/{nome}"
            subprocess.run(
                [
                    "databricks",
                    "fs",
                    "cp",
                    url,
                    str(base / nome),
                    "--recursive",
                    "-p",
                    "lakehouse",
                ],
                check=True,
            )
            (arquivo,) = (base / nome).glob("part-*.parquet")
            shutil.copyfile(arquivo, base / (nome + ".parquet"))
        auditar(base, gerar=True)
        ROOT.mkdir(exist_ok=True)
        for arquivo in base.iterdir():
            if arquivo.is_file():
                shutil.copyfile(arquivo, ROOT / arquivo.name)


if __name__ == "__main__":
    baixar()
