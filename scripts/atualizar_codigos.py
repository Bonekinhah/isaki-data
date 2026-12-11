import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser

RAIZ = Path(__file__).resolve().parent.parent
FONTE = "https://petitplanet.wiki/Redemption_Code"


class LeitorCodigos(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lendo_codigo = False
        self.texto = ""
        self.codigos = set()

    def handle_starttag(self, tag, attrs):
        if tag == "code":
            self.lendo_codigo = True
            self.texto = ""import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parent.parent
FONTE = 'https://api.miracleparade.com/v1/datasets/redeem-codes?langs=por'


def comparar(dados, existentes):
    conhecidos = {item['id'].strip().upper(): item for item in existentes}
    secoes = [s for s in dados['sections'] if s['id'] == 'codes']
    if len(secoes) != 1 or not secoes[0]['rows']:
        raise ValueError('Tabela de codigos ausente ou vazia')
    candidatos = []
    vistos = set()
    for linha in secoes[0]['rows']:
        codigo = linha['code'].strip().upper()
        if not re.fullmatch(r'[A-Z0-9]{8,30}', codigo) or codigo in vistos:
            raise ValueError('Codigo invalido ou duplicado: ' + codigo)
        vistos.add(codigo)
        if codigo not in conhecidos:
            candidatos.append({'id': codigo, 'recompensas_original': linha.get('reward', {}), 'expira_em': linha.get('until'), 'origem': linha.get('state'), 'verificado_em': linha.get('verified'), 'fonte': FONTE, 'status': 'aguardando_validacao'})
    print(f'Codigos cadastrados: {len(conhecidos)}')
    print(f'Codigos na API: {len(vistos)}')
    print(f'Novos candidatos: {len(candidatos)}')
    print('Codigos locais preservados: ' + ', '.join(sorted(set(conhecidos) - vistos)))
    for item in candidatos:
        print('NOVO CODIGO: ' + item['id'])
    return candidatos


def main():
    with (RAIZ / 'codes.json').open(encoding='utf-8') as arquivo:
        existentes = json.load(arquivo)
    req = Request(FONTE, headers={'User-Agent': 'IsakiCloud/3.0', 'Accept': 'application/json'})
    with urlopen(req, timeout=30) as resposta:
        dados = json.load(resposta)
    candidatos = comparar(dados, existentes)
    with (RAIZ / 'candidatos.json').open('w', encoding='utf-8') as arquivo:
        json.dump(candidatos, arquivo, ensure_ascii=False, indent=2)
    print('Pesquisa concluida. Banco original preservado.')


if __name__ == '__main__':
    main()


    def handle_data(self, data):
        if self.lendo_codigo:
            self.texto += data

    def handle_endtag(self, tag):
        if tag == "code" and self.lendo_codigo:
            codigo = self.texto.strip().upper()

            if (
                re.fullmatch(r"[A-Z0-9]{8,30}", codigo)
                and any(c.isdigit() for c in codigo)
                and any(c.isalpha() for c in codigo)
            ):
                self.codigos.add(codigo)

            self.lendo_codigo = False


with open(RAIZ / "codes.json", encoding="utf-8") as arquivo:
    existentes = json.load(arquivo)

conhecidos = {
    item["id"].strip().upper()
    for item in existentes
}

print("Isaki Cloud AutoSync 2.0")
print(f"Codigos cadastrados: {len(conhecidos)}")
print(f"Consultando: {FONTE}")

requisicao = Request(
    FONTE,
    headers={"User-Agent": "IsakiCloud/2.0"}
)

with urlopen(requisicao, timeout=30) as resposta:
    html = resposta.read().decode("utf-8")

leitor = LeitorCodigos()
leitor.feed(html)

encontrados = leitor.codigos

if not encontrados:
    raise RuntimeError(
        "Nenhum codigo identificado na estrutura da pagina."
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
    print(f"NOVO CODIGO: {codigo}")

print("Pesquisa concluida!")
print("Banco original preservado.")
