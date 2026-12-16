"""Fila editorial do blog.

  python3 scripts/pautas.py gerar     recria editorial/pautas.json a partir de data/cursos.json
                                      (mantém as pautas já publicadas e as escritas à mão)
  python3 scripts/pautas.py proxima   mostra a próxima pauta ainda não publicada (JSON)
  python3 scripts/pautas.py status    resumo da fila
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
from importar_cursos import slug  # noqa: E402

ARQ = RAIZ / "editorial/pautas.json"

TEMAS_GERAIS = [
    ("Segunda graduação: quando vale a pena e como aproveitar o que você já estudou", "Graduação", "segunda graduação, diplomados, aproveitamento de disciplinas"),
    ("Transferência de faculdade: como funciona e o que levar", "Graduação", "transferência, histórico escolar, análise de disciplinas"),
    ("Como organizar a rotina para estudar EAD trabalhando", "Dicas para estudar EAD", "rotina, tempo, trabalho e estudo"),
    ("Voltar a estudar depois dos 30, 40 ou 50 anos", "Graduação", "retorno aos estudos, adultos"),
    ("O que é o polo de apoio presencial e como ele ajuda o aluno EAD", "Dicas para estudar EAD", "polo, atendimento, provas, apoio"),
    ("Formação pedagógica para graduados: como se tornar professor já tendo um diploma", "Educação", "formação pedagógica, licenciatura, docência"),
    ("Pós-graduação lato sensu e stricto sensu: qual a diferença", "Pós-graduação e MBA", "lato sensu, stricto sensu, mestrado"),
    ("Como escolher um curso quando você ainda não sabe o que quer", "Graduação", "escolha de curso, autoconhecimento, mercado"),
    ("Documentos para a matrícula na faculdade: o que separar antes", "Graduação", "documentos, matrícula, ensino médio"),
    ("Como usar a nota do Enem para entrar na faculdade", "Graduação", "Enem, formas de ingresso"),
    ("Curso profissionalizante, tecnólogo ou bacharelado: qual o primeiro passo", "Graduação", "profissionalizante, tecnólogo, carreira"),
    ("Como montar uma rotina de estudos que funciona no EAD", "Dicas para estudar EAD", "método de estudo, disciplina, metas"),
]

ANGULOS_GRAD = [
    "{nome}: o que estuda, onde trabalha e como é a graduação EAD",
]
ANGULOS_POS = [
    "Pós em {nome}: para quem é e o que muda na carreira",
]


def carregar():
    return json.loads(ARQ.read_text()) if ARQ.exists() else []


def publicados():
    feitos = set()
    for arq in (RAIZ / "content/blog").glob("*.md"):
        texto = arq.read_text()
        for linha in texto.splitlines()[:15]:
            if linha.startswith("pauta:"):
                feitos.add(linha.split(":", 1)[1].strip())
    return feitos


def gerar():
    cursos = json.loads((RAIZ / "data/cursos.json").read_text())
    antigas = {p["id"]: p for p in carregar()}
    grad = [c for c in cursos["graduacao"]]
    pos = [c for c in cursos["pos"]]
    # intercala por área para não repetir o mesmo assunto em dias seguidos
    def intercalar(itens):
        por_area = {}
        for c in itens:
            por_area.setdefault(c["area"], []).append(c)
        saida = []
        while any(por_area.values()):
            for area in sorted(por_area):
                if por_area[area]:
                    saida.append(por_area[area].pop(0))
        return saida
    grad, pos = intercalar(grad), intercalar(pos)
    fila = []
    gerais = list(TEMAS_GERAIS)
    i = 0
    while grad or pos or gerais:
        # ritmo: graduação, pós, graduação, pós, tema geral a cada 5 dias
        if i % 5 == 4 and gerais:
            t, cat, foco = gerais.pop(0)
            fila.append({"id": "geral-" + slug(t), "titulo_sugerido": t, "categoria": cat, "foco": foco, "nivel": "graduacao" if cat != "Pós-graduação e MBA" else "pos"})
        elif i % 2 == 0 and grad:
            c = grad.pop(0)
            fila.append({"id": "grad-" + c["slug"], "titulo_sugerido": ANGULOS_GRAD[0].format(nome=c["nome"]), "categoria": c["area"],
                         "curso": c["nome"], "grau": c["grau"], "nivel": "graduacao",
                         "foco": "o que estuda, áreas de atuação, perfil de quem combina com o curso, como funciona no EAD, próximos passos"})
        elif pos:
            c = pos.pop(0)
            fila.append({"id": "pos-" + c["slug"], "titulo_sugerido": ANGULOS_POS[0].format(nome=c["nome"]), "categoria": "Pós-graduação e MBA",
                         "curso": c["nome"], "tipo": c["tipo"], "area": c["area"], "nivel": "pos",
                         "foco": "para quem é, o que aprofunda, como pode apoiar a carreira, pré-requisitos a confirmar"})
        elif grad:
            c = grad.pop(0)
            fila.append({"id": "grad-" + c["slug"], "titulo_sugerido": ANGULOS_GRAD[0].format(nome=c["nome"]), "categoria": c["area"],
                         "curso": c["nome"], "grau": c["grau"], "nivel": "graduacao",
                         "foco": "o que estuda, áreas de atuação, perfil, como funciona no EAD"})
        i += 1
    # pautas escritas à mão (manual: true) entram no começo
    manuais = [p for p in antigas.values() if p.get("manual")]
    ARQ.parent.mkdir(exist_ok=True)
    ARQ.write_text(json.dumps(manuais + fila, ensure_ascii=False, indent=1))
    print(f"{len(manuais) + len(fila)} pautas na fila")


def proxima():
    feitos = publicados()
    for p in carregar():
        if p["id"] not in feitos:
            print(json.dumps(p, ensure_ascii=False, indent=1))
            return
    print("{}")


def status():
    fila = carregar()
    feitos = publicados()
    print(f"{len(fila)} pautas, {len([p for p in fila if p['id'] in feitos])} publicadas, {len([p for p in fila if p['id'] not in feitos])} restantes")


if __name__ == "__main__":
    {"gerar": gerar, "proxima": proxima, "status": status}[sys.argv[1] if len(sys.argv) > 1 else "status"]()
