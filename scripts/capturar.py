"""Capturas locais do relatório. Não exige credenciais nem servidor web."""

import os
import shutil
import subprocess
import tempfile
from scripts.relatorio import PAGINA, render


def capturar():
    chrome = (
        os.getenv("CHROME_BIN")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
        or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    )
    if PAGINA.read_text(encoding="utf8") != render():
        raise ValueError("Atualize o HTML com python -m scripts.relatorio")
    pasta = PAGINA.parent / "images"
    pasta.mkdir(exist_ok=True)
    for nome in ("cotacoes", "caixa", "estimativas"):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
            arquivo = pasta / (nome + ".png")
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    "--disable-background-networking",
                    "--hide-scrollbars",
                    "--force-device-scale-factor=1.5",
                    "--window-size=1360,890",
                    "--user-data-dir=" + perfil,
                    "--screenshot=" + str(arquivo),
                    "--virtual-time-budget=1200",
                    PAGINA.as_uri() + "#" + nome,
                ],
                check=True,
                timeout=45,
                capture_output=True,
            )
            print(arquivo, arquivo.stat().st_size)


if __name__ == "__main__":
    capturar()
