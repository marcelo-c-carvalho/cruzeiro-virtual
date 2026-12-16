"""Converte fonte/planilha-cursos.json (exportada da planilha "Cursos Cruzeiro Jaguariuna")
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


def grau_e_nome(bruto):
    """Separa o grau e o público ('para quem já tem diploma de...') do nome do curso."""
    nome = bruto.strip()
    publico = None
    grau = None
    if nome.startswith("CST EM "):
        grau = "Tecnólogo"
        nome = nome[7:]
    partes = re.findall(r"\(([^)]*)\)?", nome)
    nome_base = re.sub(r"\s*\([^)]*\)?", "", nome).strip()
    for p in partes:
        pu = p.upper()
        if "P/ EGRESSO" in pu or "PARA BACH" in pu or "P/ BACH" in pu or "LICENCIADOS" in pu or "LIC. EM" in pu or "PARA OFICIAIS" in pu or "EGRESSO" in pu:
            publico = p
        elif "BACH" in pu:
            grau = "Bacharelado"
        elif "LICENCIATURA" in pu:
            grau = "Licenciatura"
        elif "ÁREA BÁSICA" in pu:
            grau = "Área básica de ingresso"
    return grau, nome_base, publico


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
    "DIREITO": "Direito", "EDUCAÇÃO": "Educação", "ENGENHARIA": "Engenharia",
    "GESTÃO E NEGÓCIOS": "Gestão e negócios", "SAÚDE E BEM-ESTAR": "Saúde e bem-estar", "TECNOLOGIA": "Tecnologia",
}


def main():
    d = json.loads((RAIZ / "fonte/planilha-cursos.json").read_text())
    graduacao = {}
    for linha in d["Graduação"][1:]:
        bruto = (linha.get("A") or "").strip()
        if not bruto:
            continue
        grau, base, publico = grau_e_nome(bruto)
        nome = titulo(base)
        chave = slug(nome + " " + (grau or ""))
        area = next(a for a, rx in AREA_GRAD if re.search(rx, bruto))
        item = graduacao.setdefault(chave, {
            "nome": nome, "grau": grau or "Graduação", "area": area,
            "ead": False, "categoria_planilha": set(), "trilhas_diplomados": set(), "slug": chave,
        })
        cat = (linha.get("B") or "").strip()
        item["categoria_planilha"].add(cat)
        if cat == "EAD":
            item["ead"] = True
        if publico:
            item["trilhas_diplomados"].add(titulo(publico.replace("P/", "para").replace("BACH", "bacharéis")))
    # Programas de formação pedagógica viram um grupo só; trilhas para diplomados entram no curso principal.
    formacao_ped = []
    principais = {}
    for chave, item in list(graduacao.items()):
        if re.match(r"(?i)form\.? ?ped|prog\.esp|formação pedagógica", item["nome"]):
            disc = re.split(r"\s+-\s*|-(?=[A-ZÁ-Ú])|Licenciados -|em ", item["nome"])[-1].strip(" -")
            formacao_ped.append(disc)
            del graduacao[chave]
    for chave, item in list(graduacao.items()):
        if item["grau"] == "Graduação" and item["trilhas_diplomados"]:
            alvo = next((o for o in graduacao.values() if o is not item and o["nome"] == item["nome"]), None)
            if alvo:
                alvo["trilhas_diplomados"] = set(alvo["trilhas_diplomados"]) | set(item["trilhas_diplomados"])
                del graduacao[chave]
    grad = []
    for item in graduacao.values():
        item["categoria_planilha"] = sorted(item["categoria_planilha"])
        item["trilhas_diplomados"] = sorted(item["trilhas_diplomados"])
        grad.append(item)
    grad.sort(key=lambda i: slug(i["nome"]))

    pos = []
    vistos = set()
    for linha in d["Pós-Graduação"][1:]:
        bruto = (linha.get("B") or "").strip().rstrip(".")
        if not bruto:
            continue
        nome = titulo(bruto)
        nome = re.sub(r"^MBA Em ", "MBA em ", nome).replace("MBA em Executivo", "MBA Executivo").replace("(T&d)", "(T&D)").replace("IOT", "IoT")
        chave = slug(nome)
        if chave in vistos:
            continue
        vistos.add(chave)
        pos.append({
            "nome": nome, "area": AREA_POS.get(linha.get("A", "").strip(), titulo(linha.get("A", ""))),
            "tipo": "MBA" if nome.upper().startswith("MBA") else "Especialização", "slug": chave,
        })
    pos.sort(key=lambda i: (i["area"], slug(i["nome"])))

    prof = [{"nome": titulo(re.sub(r"^PROFISSIONALIZANTE DE ", "", (l.get("A") or "").strip())), "slug": slug(l.get("A", ""))}
            for l in d["Profissionalizantes"][1:] if (l.get("A") or "").strip()]

    destino = RAIZ / "data/cursos.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps({
        "fonte": "Planilha 'Cursos Cruzeiro Jaguariuna' (Google Drive), importada em 16/12/2026",
        "graduacao": grad, "formacao_pedagogica": sorted(set(formacao_ped)), "pos": pos, "profissionalizantes": prof,
    }, ensure_ascii=False, indent=1))
    print(len(grad), "graduações,", len(pos), "pós,", len(prof), "profissionalizantes")


if __name__ == "__main__":
    main()
