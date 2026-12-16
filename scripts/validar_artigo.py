"""Confere os artigos do blog antes da publicação.

  python3 scripts/validar_artigo.py              valida todos os artigos
  python3 scripts/validar_artigo.py ARQUIVO.md   valida um artigo

Sai com código 1 se encontrar problema. Regras em editorial/GUIA-EDITORIAL.md.
"""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "content/blog"

PROIBIDOS = [
    (r"R\$\s?\d", "preço em reais: valores mudam por turma, não publique"),
    (r"\d+\s?%", "percentual: não publique números de desconto, empregabilidade ou estatística sem fonte"),
    (r"(?i)nota\s+(máxima|5|4)\s+no\s+mec|conceito\s+\d\s+no\s+mec", "nota do MEC: só com fonte oficial verificada"),
    (r"(?i)garant(e|imos|ido)\s+(emprego|vaga|aprovação|salário)", "promessa de resultado"),
    (r"(?i)salário(s)?\s+(de|médio|inicial)\s+", "faixa salarial sem fonte"),
    (r"(?i)últimas vagas|vagas limitadas|só hoje|corra", "escassez falsa"),
    (r"(?i)\bdepoimento\b|disse (a|o) alun", "depoimento: só com autorização e texto real"),
    (r"(?i)como (um|uma) (IA|inteligência artificial|modelo de linguagem)", "texto de assistente vazou para o artigo"),
    (r"(?i)em resumo,|em conclusão,|no mundo (atual|de hoje)|cada vez mais (importante|relevante)|não é apenas .* mas também|vale ressaltar|é importante ressaltar|mergulhar|desvendar|jornada (acadêmica|profissional) é única", "clichê de texto gerado por IA: reescreva com naturalidade"),
    (r"—", "travessão longo: use vírgula, dois-pontos ou ponto"),
]


def validar(arq, slugs_vistos):
    problemas = []
    bruto = arq.read_text()
    m = re.match(r"---\n(.*?)\n---\n(.*)", bruto, flags=re.S)
    if not m:
        return ["cabeçalho --- ausente"]
    meta = dict((k.strip(), v.strip().strip("\"")) for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l))
    corpo = m.group(2)
    if not re.match(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$", arq.name):
        problemas.append("nome do arquivo deve ser AAAA-MM-DD-slug-sem-acentos.md")
    for campo in ("titulo", "descricao", "data", "categoria"):
        if not meta.get(campo):
            problemas.append(f"campo {campo} ausente")
    if meta.get("data") and not arq.name.startswith(meta["data"]):
        problemas.append("data do cabeçalho diferente da data no nome do arquivo")
    if len(meta.get("titulo", "")) > 95:
        problemas.append("título longo demais (máx. 95 caracteres)")
    d = meta.get("descricao", "")
    if not 70 <= len(d) <= 170:
        problemas.append(f"descrição com {len(d)} caracteres (use 70 a 170)")
    palavras = len(re.findall(r"\w+", corpo))
    if not 500 <= palavras <= 1600:
        problemas.append(f"{palavras} palavras (use 500 a 1600)")
    if len(re.findall(r"^## ", corpo, flags=re.M)) < 3:
        problemas.append("use ao menos 3 subtítulos ##")
    if not re.search(r"\]\(/(graduacao|pos-graduacao)/", corpo):
        problemas.append("inclua um link para /graduacao/ ou /pos-graduacao/")
    if re.search(r"^# ", corpo, flags=re.M):
        problemas.append("não use título # no corpo (o título vem do cabeçalho)")
    for rx, motivo in PROIBIDOS:
        achado = re.search(rx, corpo + " " + meta.get("titulo", "") + " " + d)
        if achado:
            problemas.append(f"{motivo} (trecho: “{achado.group(0)}”)")
    s = arq.stem[11:]
    if s in slugs_vistos:
        problemas.append(f"slug repetido: {s}")
    slugs_vistos.add(s)
    return problemas


def main():
    arquivos = [Path(a) for a in sys.argv[1:]] or sorted(PASTA.glob("*.md"))
    vistos = set()
    if sys.argv[1:]:
        vistos = {a.stem[11:] for a in PASTA.glob("*.md") if a.resolve() not in {x.resolve() for x in arquivos}}
    erro = False
    for arq in arquivos:
        probs = validar(arq, vistos)
        if probs:
            erro = True
            print(f"✗ {arq.name}")
            for p in probs:
                print(f"   - {p}")
        else:
            print(f"✓ {arq.name}")
    sys.exit(1 if erro else 0)


if __name__ == "__main__":
    main()
