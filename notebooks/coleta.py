"""Clientes HTTP e contrato de cada arquivo bruto."""
import calendar
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BCB = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"


def janela(ano, mes):
    return date(ano, mes, 1), date(ano, mes, calendar.monthrange(ano, mes)[1])


def obter(http, url, params):
    r = http.get(url, params=params, timeout=60)
    r.raise_for_status()
    return r.content


def validar(fonte, raw, inicio, fim):
    obj = json.loads(raw)
    if fonte == "sgs1":
        itens = obj
        datas = [datetime.strptime(x["data"], "%d/%m/%Y").date() for x in itens]
        if len(set(datas)) != len(datas):
            raise ValueError("Dia repetido no SGS")
    if not isinstance(itens, list) or not itens or any(not inicio <= d <= fim for d in datas):
        raise ValueError("Fatia vazia ou fora do mês")
    canon = json.dumps(itens, sort_keys=True).encode()
    return len(itens), hashlib.sha256(canon).hexdigest()


def baixar(http, fonte, inicio, fim):
    if fonte == "sgs1":
        p = dict(formato="json", dataInicial=inicio.strftime("%d/%m/%Y"),
                 dataFinal=fim.strftime("%d/%m/%Y"))
        raw = obter(http, BCB, p)
        n = len(json.loads(raw))
    else:
        raise ValueError(fonte)
    qtd, digest = validar(fonte, raw, inicio, fim)
    if qtd != n:
        raise ValueError(f"API={n}, recebido={qtd}")
    return raw, qtd, digest


def executar(raiz, fonte, ano, extrair):
    http = requests.Session()
    http.mount("https://", HTTPAdapter(max_retries=Retry(
        total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
    arquivos = {}
    for mes in range(1, 13):
        pasta = Path(raiz)/f"ano={ano}"/f"mes={mes:02}"
        inicio, fim = janela(ano, mes)
        existentes = sorted(pasta.glob("*.json"))
        ultimo = existentes[-1] if existentes else None
        if extrair:
            raw, n, digest = baixar(http, fonte, inicio, fim)
            if not ultimo or not ultimo.name.endswith(digest+".json"):
                pasta.mkdir(parents=True, exist_ok=True)
                agora = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
                ultimo = pasta/f"{agora}_{digest}.json"
                ultimo.write_bytes(raw)
                existentes.append(ultimo)
            print(inicio, "API", n, "arquivo", ultimo.name)
        if not existentes:
            raise FileNotFoundError(pasta)
        for arq in existentes:
            conteudo = arq.read_bytes()
            qtd, chave = validar(fonte, conteudo, inicio, fim)
            if not arq.name.endswith(chave+".json"):
                raise ValueError(f"Conteúdo alterado em {arq}")
            arquivos[str(arq)] = (qtd, hashlib.sha256(conteudo).hexdigest())
    return arquivos


if __name__ == "__main__":
    import sys
    executar("dados/"+sys.argv[1], sys.argv[1], int(sys.argv[2]), True)
