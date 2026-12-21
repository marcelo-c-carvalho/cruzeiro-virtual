"""Converte fonte/cursos-cruzeiro-jaguariuna.xlsx (exportada da planilha "Cursos Cruzeiro Jaguariuna")
em data/cursos.json, com nomes legíveis e áreas para o catálogo e o blog.

Uso: python3 scripts/importar_cursos.py
"""
import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

ACENTOS = {
    "administracao": "administração", "agronegocio": "agronegócio", "alfabetizacao": "alfabetização",
    "analise": "análise", "analises": "análises", "analitycs": "analytics", "ageis": "ágeis", "agil": "ágil",
    "assistencia": "assistência", "automacao": "automação", "avaliacao": "avaliação", "avancada": "avançada",
    "basico": "básico", "bilingue": "bilíngue", "biomecanica": "biomecânica", "calculos": "cálculos",
    "ciberespaco": "ciberespaço", "ciberseguranca": "cibersegurança", "ciencia": "ciência", "ciencias": "ciências",
    "cirurgico": "cirúrgico", "clinica": "clínica", "clinicas": "clínicas", "clinicos": "clínicos",
    "comercio": "comércio", "computacao": "computação", "comunicacao": "comunicação", "conciliacao": "conciliação",
    "consultorios": "consultórios", "contabil": "contábil", "coordenacao": "coordenação", "criacao": "criação",
    "decisoes": "decisões", "deficiencia": "deficiência", "distancia": "distância", "disturbios": "distúrbios",
    "docencia": "docência", "economica": "econômica", "educacao": "educação", "elaboracao": "elaboração",
    "emergencia": "emergência", "enfase": "ênfase", "estatistica": "estatística", "estetica": "estética",
    "estrategias": "estratégias", "estrategica": "estratégica", "etica": "ética", "exercicio": "exercício",
    "familia": "família", "familias": "famílias", "farmaceutica": "farmacêutica", "farmaceutico": "farmacêutico",
    "farmacia": "farmácia", "farmacias": "farmácias", "financas": "finanças", "fisica": "física",
    "fisiopatologicos": "fisiopatológicos", "formacao": "formação", "gamificacao": "gamificação",
    "gestao": "gestão", "ginecologica": "ginecológica", "governanca": "governança", "historia": "história",
    "homeopatica": "homeopática", "imobiliario": "imobiliário", "inclusao": "inclusão", "industria": "indústria",
    "informacao": "informação", "inovacao": "inovação", "inteligencia": "inteligência",
    "interpretacao": "interpretação", "juridica": "jurídica", "juridicas": "jurídicas",
    "laboratorio": "laboratório", "legislacao": "legislação", "lideranca": "liderança", "liderancas": "lideranças",
    "lingua": "língua", "logistica": "logística", "ludico": "lúdico", "maquina": "máquina",
    "matematica": "matemática", "mediacao": "mediação", "medico": "médico", "metodos": "métodos",
    "negocios": "negócios", "neurociencias": "neurociências", "nutricao": "nutrição", "opticas": "ópticas",
    "optometricos": "optométricos", "orcamentaria": "orçamentária", "organizacoes": "organizações",
    "orientacao": "orientação", "pedagogica": "pedagógica", "pericia": "perícia", "politicas": "políticas",
    "praticas": "práticas", "precos": "preços", "previdenciario": "previdenciário", "producao": "produção",
    "protecao": "proteção", "protese": "prótese", "psicanalise": "psicanálise", "publica": "pública",
    "publicas": "públicas", "publico": "público", "quimica": "química", "relacoes": "relações",
    "renovaveis": "renováveis", "sanitaria": "sanitária", "saude": "saúde", "seguranca": "segurança",
    "servico": "serviço", "servicos": "serviços", "sucessoes": "sucessões", "supervisao": "supervisão",
    "sustentaveis": "sustentáveis", "sustentavel": "sustentável", "tecnologico": "tecnológico",
    "telecomunicacoes": "telecomunicações", "toxicologicas": "toxicológicas", "transformacao": "transformação",
    "transmidia": "transmídia", "transmidias": "transmídias", "trabalhista": "trabalhista",
    "tributario": "tributário", "urgencia": "urgência", "vigilancia": "vigilância", "visao": "visão",
    "economia": "economia", "oculares": "oculares", "esportiva": "esportiva", "mercado": "mercado",
}
MINUSCULAS = {"a", "ao", "com", "da", "das", "de", "do", "dos", "e", "em", "na", "no", "para", "o", "as", "os"}
SIGLAS = {"mba", "ia", "tea", "eja", "esg", "bi", "cio", "cdo", "dpo", "devops", "ux", "ui", "lgpd", "ti", "gpi"}


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def titulo(texto):
    palavras = re.split(r"(\s+|[-:,/()])", texto.strip())
    saida = []
    primeira = True
    for p in palavras:
        if not p or re.fullmatch(r"\s+|[-:,/()]", p):
            saida.append(p)
            continue
        baixa = p.lower()
        baixa = ACENTOS.get(baixa, baixa)
        if baixa in SIGLAS:
            saida.append(baixa.upper() if baixa != "devops" else "DevOps")
        elif baixa in MINUSCULAS and not primeira:
            saida.append(baixa)
        else:
            saida.append(baixa[:1].upper() + baixa[1:])
        primeira = False
    return "".join(saida).replace("Surdo-cegueira", "Surdocegueira")


AREA_GRAD = [
    ("Tecnologia", r"COMPUTA|SISTEMAS|SOFTWARE|DADOS|CIBER|NUVEM|REDES|CODING|DESENVOLVIMENTO|INTERNET|JOGOS|SEGURANÇA DA INFORMAÇÃO|TECNOLOGIA DA INFORMAÇÃO|BANCO DE DADOS|MECATR|INTELIG"),
    ("Saúde e bem-estar", r"NATUROLOGIA|ENFERMAGEM|FARMÁCIA|BIOMEDICINA|NUTRIÇÃO|FISIOTERAPIA|ESTÉTICA|GERONTOLOGIA|PODOLOGIA|TERAPIA|HOSPITALAR|SAÚDE|RADIOLOGIA|OPTOMETRIA|PSICOLOGIA|FONO|BIOLÓGICAS \(BACH|EDUCAÇÃO FÍSICA \(BACH|VETERIN|ODONTO|ANÁLISES CLÍNICAS|ESTÉTICA"),
    ("Educação e licenciaturas", r"LICENCIATURA|LICENCIADOS|LIC\. EM|PEDAGOGIA|LETRAS|EDUCAÇÃO|ÁREA BÁSICA"),
    ("Engenharia e exatas", r"ENGENHARIA|PRODUÇÃO INDUSTRIAL|QUALIDADE|ARQUITETURA|AGRONOMIA|AMBIENTAL|SEGURANÇA NO TRABALHO|LOGÍSTICA|FÍSICA|MATEMÁTICA|QUÍMICA"),
    ("Humanidades", r"FILOSOFIA|HISTÓRIA|GEOGRAFIA|SOCIAIS|PSICANAL|HUMANIDADES|TEOLOGIA"),
    ("Direito e segurança", r"DIREITO|JURÍDIC|CRIMINOLOGIA|PENAIS|SEGURANÇA PÚBLICA|SEGURANÇA PRIVADA|PERÍCIA|CONCILIAÇÃO|NOTARIAIS|TRÂNSITO|CIÊNCIA POLÍTICA"),
    ("Comunicação, design e artes", r"DESIGN|FOTOGRAFIA|AUDIOVISUAL|MIDIÁTICA|CULTURAL|JORNALISMO|PUBLICIDADE|INFLUENCIADOR|ANIMAÇÃO|MODA|GASTRONOMIA|EVENTOS|RELAÇÕES PÚBLICAS|ARTES|MÚSICA"),
    ("Gestão e negócios", r"."),
]
AREA_POS = {
    "DIREITO": "Direito", "DIRETO": "Direito", "NEGÓCIOS, MARKETING E TECNOLOGIA": "Gestão e negócios", "EDUCAÇÃO": "Educação", "ENGENHARIA": "Engenharia",
    "GESTÃO E NEGÓCIOS": "Gestão e negócios", "SAÚDE E BEM-ESTAR": "Saúde e bem-estar", "TECNOLOGIA": "Tecnologia",
}


def ler_planilha():
    """Lê fonte/cursos-cruzeiro-jaguariuna.xlsx (exportada do Google Drive)."""
    import openpyxl
    wb = openpyxl.load_workbook(RAIZ / "fonte/cursos-cruzeiro-jaguariuna.xlsx", read_only=True, data_only=True)
    abas = {}
    for ws in wb:
        abas[ws.title] = [tuple("" if v is None else str(v).strip() for v in linha) for linha in ws.iter_rows(min_row=2, values_only=True)]
    return abas


def semestres(v):
    try:
        return int(float(v))
    except ValueError:
        return None


def main():
    abas = ler_planilha()
    graduacao, versoes, formacao_ped = {}, [], set()
    for linha in abas["Graduação"]:
        bruto, dur, grau, modal = (list(linha) + ["", "", "", ""])[:4]
        if not bruto:
            continue
        if re.match(r"(?i)form(\.|ação|acao)? ?ped", bruto):
            formacao_ped.add(titulo(re.split(r"\s+-\s+", bruto)[-1].replace("port.", "português").replace("ing", "inglês") if bruto.lower().endswith(" ing") else re.split(r"\s+-\s+", bruto)[-1]))
            continue
        nome = titulo(re.sub(r"\s*2\.0$", "", bruto))
        item = {"nome": nome, "grau": grau or "Graduação", "duracao": semestres(dur), "modalidade": modal or "",
                "slug": slug(nome + " " + (grau or ""))}
        if re.search(r"2\.0$", bruto):
            versoes.append(item)
            continue
        if item["slug"] in graduacao:
            continue
        item["area"] = next(a for a, rx in AREA_GRAD if re.search(rx, f"{bruto.upper()} ({(grau or '').upper()})"))
        item["ead"] = item["modalidade"] == "Digital"
        item["versao_2_0"] = []
        graduacao[item["slug"]] = item
    # "2.0": versões mais curtas do mesmo curso; ficam junto do curso principal.
    for v in versoes:
        alvo = graduacao.get(v["slug"]) or next((g for g in graduacao.values() if slug(g["nome"]) == slug(v["nome"])), None)
        if alvo and v["duracao"] and v["duracao"] not in alvo["versao_2_0"]:
            alvo["versao_2_0"].append(v["duracao"])
        elif not alvo:
            print("aviso: versão 2.0 sem curso principal:", v["nome"], v["grau"])
    grad = sorted(graduacao.values(), key=lambda i: slug(i["nome"]))
    for g in grad:
        g["versao_2_0"].sort()

    # A aba traz, em sequência: pós-graduações, aperfeiçoamentos, cursos curtos e profissionalizantes.
    # Só o primeiro bloco é pós; ele termina na primeira linha "Aperfeiçoamento em ...".
    linhas_pos = []
    for linha in abas["Pós-Graduação"]:
        if linha and linha[0].lower().startswith(("aperfeiçoamento", "profissionalizante")):
            break
        linhas_pos.append(linha)
    pos, por_chave = [], {}
    for linha in linhas_pos:
        bruto, area_bruta, prazo = (list(linha) + ["", "", ""])[:3]
        bruto = bruto.rstrip(".")
        if not bruto:
            continue
        nome = titulo(bruto)
        nome = re.sub(r"^MBA Em ", "MBA em ", nome).replace("MBA em Executivo", "MBA Executivo").replace("(T&d)", "(T&D)").replace("(Ted)", "(T&D)").replace("(Pmo)", "(PMO)").replace("IOT", "IoT").replace(" Esg ", " ESG ").replace(" Sst,", " SST,")
        chave = slug(nome)
        meses = semestres(prazo.split()[0]) if prazo else None
        if chave in por_chave:
            if meses and meses not in por_chave[chave]["meses"]:
                por_chave[chave]["meses"].append(meses)
            continue
        area = AREA_POS.get(area_bruta.upper(), titulo(area_bruta))
        item = {"nome": nome, "area": area, "tipo": "MBA" if nome.upper().startswith("MBA") else "Especialização",
                "meses": [meses] if meses else [], "slug": chave}
        por_chave[chave] = item
        pos.append(item)
    for item in pos:
        item["meses"].sort()
    pos.sort(key=lambda i: (i["area"], slug(i["nome"])))

    prof = [{"nome": titulo(re.sub(r"^PROFISSIONALIZANTE DE ", "", l[0])), "slug": slug(l[0])}
            for l in abas["Profissionalizantes"] if l and l[0]]

    destino = RAIZ / "data/cursos.json"
    destino.write_text(json.dumps({
        "fonte": "Planilha 'Cursos Cruzeiro Jaguariuna' (Google Drive), importada em " + __import__("datetime").date.today().strftime("%d/%m/%Y"),
        "graduacao": grad, "formacao_pedagogica": sorted(formacao_ped), "pos": pos, "profissionalizantes": prof,
    }, ensure_ascii=False, indent=1))
    print(len(grad), "graduações,", len(pos), "pós,", len(prof), "profissionalizantes,", len(formacao_ped), "formações pedagógicas")


if __name__ == "__main__":
    main()
