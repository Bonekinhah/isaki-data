import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from html import unescape

RAIZ = Path(__file__).resolve().parent.parent

FONTE = "https://petitplanet.wiki/Redemption_Code"

with open(RAIZ / "codes.json", encoding="utf-8") as arquivo:
    existentes = json.load(arquivo)

conhecidos = {
    item["id"].strip().upper()
    for item in existentes
}

print("Isaki Cloud - Pesquisa de codigos")
print(f"Codigos cadastrados: {len(conhecidos)}")
print(f"Consultando: {FONTE}")

requisicao = Request(
    FONTE,
    headers={"User-Agent": "IsakiCloud/1.0"}
)

with urlopen(requisicao, timeout=30) as resposta:
    html = resposta.read().decode("utf-8")

texto = unescape(re.sub(r"<[^>]+>", " ", html))

encontrados = set(
    re.findall(
        r"\bPTPL[A-Z0-9]{4,30}\b",
        texto
    )
)

if not encontrados:
    raise RuntimeError(
        "Nenhum codigo encontrado. Verifique a fonte."
    )

novos = sorted(encontrados - conhecidos)

candidatos = [
    {
        "id": codigo,
        "fonte": FONTE,
        "status": "aguardando_validacao"
    }
    for codigo in novos
]

with open(
    RAIZ / "candidatos.json",
    "w",
    encoding="utf-8"
) as arquivo:
    json.dump(
        candidatos,
        arquivo,
        ensure_ascii=False,
        indent=2
    )

print(f"Codigos encontrados: {len(encontrados)}")
print(f"Novos candidatos: {len(novos)}")

for codigo in novos:
    print(f"Possivel novo codigo: {codigo}")

print("Pesquisa concluida!")
print("Banco original preservado.")
