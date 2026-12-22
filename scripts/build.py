"""Gera o site estático em site/ a partir de data/, content/blog/ e static/.

Uso: python3 scripts/build.py
Sem dependências externas (Python 3.9+).

Arquivos editáveis sem mexer no código:
  data/site.json             contatos, endereço, GTM, domínio
  data/campanha.json         bloco de condições da home e faixa do topo
  data/areas.json            áreas, textos gerais e perguntas do guia de cursos
  data/conteudo-cursos.json  texto próprio dos cursos em destaque (são os indexados)
  data/cursos.json           catálogo (gerado por scripts/importar_cursos.py)
"""
import collections
import colorsys
import datetime as dt
import hashlib
import html
import json
import math
import re
import shutil
import unicodedata
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "site"


def ler(nome):
    return json.loads((RAIZ / "data" / nome).read_text())


CFG = ler("site.json")
CURSOS = ler("cursos.json")
AREAS_CFG = ler("areas.json")
AREAS = AREAS_CFG["areas"]
CAMP = ler("campanha.json")
CONT = ler("conteudo-cursos.json")
HOJE = dt.date.today()
ANO = 2027
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
e = html.escape
VERSAO = "dev"


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def data_br(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


# ---------------------------------------------------------------- WhatsApp
MSG = {
    "geral": "Olá! Vim pelo site e quero informações sobre os cursos.",
    "graduacao": f"Olá! Quero começar uma graduação e gostaria de receber informações sobre cursos, mensalidades e formas de ingresso para {ANO}.",
    "pos": f"Olá! Tenho interesse em pós-graduação e gostaria de receber informações sobre cursos, mensalidades e condições para {ANO}.",
    "mba": f"Olá! Tenho interesse em um MBA e gostaria de receber informações sobre cursos, mensalidades e condições para {ANO}.",
    "transferencia": f"Olá! Quero transferir minha faculdade e gostaria de entender como funciona a análise do meu histórico e as condições para {ANO}.",
    "segunda": f"Olá! Já tenho diploma e quero fazer uma segunda graduação. Gostaria de saber como funciona o ingresso e as condições para {ANO}.",
    "valores": f"Olá! Quero consultar a mensalidade e as condições para {ANO}.",
    "orientacao": "Olá! Ainda não sei qual curso escolher e gostaria de uma orientação.",
    "curta": "Olá! Vi os cursos de curta duração no site e gostaria de receber informações sobre valores e como funcionam.",
}


def msg_curso(nome):
    return f"Olá! Tenho interesse no curso de {nome} e gostaria de receber informações sobre mensalidades, formas de ingresso e condições para {ANO}."


def whats(texto, local=""):
    url = f"https://api.whatsapp.com/send?phone={CFG['whatsapp']}&text={quote(texto)}"
    return f'href="{url}" target="_blank" rel="noopener" data-local="{e(local)}"'


# ---------------------------------------------------------------- catálogo
def area_chave(nome_area, nivel):
    campo = "grad" if nivel == "graduacao" else "pos"
    for k, a in AREAS.items():
        if nome_area in a[campo]:
            return k
    raise SystemExit(f"área sem correspondência em data/areas.json: {nome_area} ({nivel})")


def montar_cursos():
    lista = []
    nomes = collections.Counter(c["nome"] for c in CURSOS["graduacao"])
    for c in CURSOS["graduacao"]:
        s = slug(c["nome"]) if nomes[c["nome"]] == 1 else slug(c["nome"] + " " + c["grau"])
        lista.append(dict(nome=c["nome"], nivel="graduacao", formacao=c["grau"], area=area_chave(c["area"], "graduacao"),
                          ead=c.get("modalidade") != "Semipresencial", duracao=c.get("duracao"), url=f"/graduacao/{s}/", chave=c["slug"],
                          conteudo=CONT["graduacao"].get(c["slug"]), versao_2_0=c.get("versao_2_0", [])))
    for c in CURSOS["pos"]:
        lista.append(dict(nome=c["nome"], nivel="pos", formacao=c["tipo"], area=area_chave(c["area"], "pos"), ead=True,
                          duracao=None, meses=c.get("meses", []),
                          url=f"/pos-graduacao/{slug(c['nome'])}/", chave=c["slug"], conteudo=CONT["pos"].get(c["slug"]), versao_2_0=[]))
    urls = collections.Counter(c["url"] for c in lista)
    repetidas = [u for u, n in urls.items() if n > 1]
    if repetidas:
        raise SystemExit(f"URLs de curso repetidas: {repetidas}")
    chaves = {c["chave"] for c in lista}
    for grupo in ("graduacao", "pos"):
        for k in CONT[grupo]:
            if k not in chaves:
                raise SystemExit(f"data/conteudo-cursos.json: curso não encontrado no catálogo: {k}")
    return lista


TODOS = montar_cursos()
GRAD = [c for c in TODOS if c["nivel"] == "graduacao"]
POS = [c for c in TODOS if c["nivel"] == "pos"]
MBAS = [c for c in POS if c["formacao"] == "MBA"]
DESTAQUES = [c for c in TODOS if c["conteudo"]]


def modalidade(c):
    return "EAD" if c["ead"] else "Semipresencial"


def mod_chave(c):
    return "ead" if c["ead"] else "semi"


def semestres(n):
    if not n:
        return ""
    anos = {1: "meio ano", 2: "1 ano", 3: "1 ano e meio"}.get(n) or (f"{n // 2} anos" + (" e meio" if n % 2 else ""))
    return f"{n} semestres ({anos})"


def prazo_meses(c):
    m = c.get("meses") or []
    return (" ou ".join(str(n) for n in m) + " meses") if m else ""


def duracao(c):
    return semestres(c["duracao"]) or prazo_meses(c) or "Informada na consulta"


def presencial(c):
    if c["nivel"] == "graduacao" and c["ead"]:
        return "Curso EAD, com aulas e atividades no ambiente virtual. Se a matriz tiver estágio ou avaliação presencial, a equipe informa onde e quando acontecem antes da matrícula."
    if c["ead"]:
        return "Curso na modalidade EAD. Se houver alguma atividade presencial, a equipe informa onde e quando acontece antes da matrícula."
    return "Curso semipresencial: parte das atividades acontece presencialmente, no polo ou em locais indicados pela instituição. A equipe informa a frequência e o local antes da matrícula."


# ---------------------------------------------------------------- arte gerada (SVG)
def cor(h, s, l, a=None):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l / 100, s / 100)
    hexa = "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))
    return hexa + ("%02x" % round(a * 255) if a is not None else "")


def pontos_estrela(cx, cy, R, r, rot=-90):
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36)
        raio = R if i % 2 == 0 else r
        pts.append(f"{cx + raio * math.cos(ang):.1f},{cy + raio * math.sin(ang):.1f}")
    return " ".join(pts)


def arte(semente, matiz, classe="arte"):
    """Constelação determinística: mesma semente, mesmo desenho."""
    h = hashlib.sha1(semente.encode()).digest()
    v = [b / 255 for b in h]
    gid = "a" + h.hex()[:8]
    W, H = 400, 250
    pts = sorted((40 + v[i] * 320, 40 + v[i + 7] * 170) for i in range(7))
    linha = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    nos = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{2 + v[i] * 2.2:.1f}" fill="#e8f7ff"/>' for i, (x, y) in enumerate(pts))
    poeira = "".join(f'<circle cx="{v[(i * 3) % 20] * W:.0f}" cy="{v[(i * 7 + 5) % 20] * H:.0f}" r=".9" fill="#bfe8ff" opacity="{.25 + v[i % 20] * .5:.2f}"/>' for i in range(18))
    sx, sy = pts[-1]
    sx, sy = min(max(sx, 90), 320), min(max(sy, 70), 180)
    return (f'<svg class="{classe}" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{cor(matiz + 5, 95, 11)}"/>'
            f'<stop offset="1" stop-color="{cor(matiz - 8, 90, 27)}"/></linearGradient>'
            f'<radialGradient id="{gid}l" cx="{sx / W:.2f}" cy="{sy / H:.2f}" r=".55"><stop offset="0" stop-color="#3cc3f2" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="#3cc3f2" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#{gid})"/><rect width="{W}" height="{H}" fill="url(#{gid}l)"/>{poeira}'
            f'<polyline points="{linha}" fill="none" stroke="#9fdcf7" stroke-opacity=".45" stroke-width="1"/>{nos}'
            f'<ellipse cx="{sx:.0f}" cy="{sy:.0f}" rx="64" ry="20" fill="none" stroke="#2fb4ea" stroke-width="2.4" transform="rotate(-16 {sx:.0f} {sy:.0f})" stroke-dasharray="150 80"/>'
            f'<polygon points="{pontos_estrela(sx, sy, 34, 14)}" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/></svg>')


def arte_curso(c):
    return arte(c["url"], AREAS[c["area"]]["matiz"])


# ---------------------------------------------------------------- ícones
SVG_SETA = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
SVG_BUSCA = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="m16 16 4.5 4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
SVG_WHATS = '<svg class="ic" viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3zm0 23.4c-2.1 0-4.1-.6-5.9-1.7l-.4-.3-3.8 1.2 1.2-3.7-.3-.4c-1.2-1.8-1.8-3.8-1.8-5.9C5 9.9 9.9 5.2 16 5.2s11 4.7 11 10.6-4.9 10.6-11 10.6zm6-7.9c-.3-.2-2-1-2.3-1.1-.3-.1-.5-.2-.8.2l-1 1.3c-.2.2-.4.2-.7.1-.3-.2-1.4-.5-2.7-1.7-1-.9-1.7-2-1.9-2.3-.2-.3 0-.5.1-.7l.5-.6.3-.6c.1-.2 0-.4 0-.6l-1-2.5c-.3-.7-.6-.6-.8-.6h-.7c-.2 0-.6.1-.9.4-.3.3-1.2 1.2-1.2 2.9s1.2 3.4 1.4 3.6c.2.2 2.4 3.6 5.8 5.1.8.4 1.4.6 1.9.7.8.3 1.6.2 2.2.1.7-.1 2-.8 2.3-1.6.3-.8.3-1.5.2-1.6-.1-.2-.3-.3-.6-.4z"/></svg>'
SVG_ESTRELA = f'<svg class="ic-estrela" viewBox="0 0 40 40" aria-hidden="true"><polygon points="{pontos_estrela(20, 21, 17, 7)}" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/></svg>'


# ---------------------------------------------------------------- markdown (blog)
def inline(t):
    t = e(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}"' + (' target="_blank" rel="noopener"' if m.group(2).startswith("http") else "") + f">{m.group(1)}</a>", t)
    return t


def markdown(md):
    saida, para, lista, tipo = [], [], [], None

    def fecha_para():
        if para:
            saida.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    def fecha_lista():
        nonlocal tipo
        if lista:
            saida.append(f"<{tipo}>" + "".join(f"<li>{inline(i)}</li>" for i in lista) + f"</{tipo}>")
            lista.clear()
        tipo = None

    for linha in md.splitlines():
        s = linha.strip()
        if not s:
            fecha_para(); fecha_lista(); continue
        m = re.match(r"(#{2,3})\s+(.*)", s)
        if m:
            fecha_para(); fecha_lista()
            n = len(m.group(1))
            saida.append(f'<h{n} id="{slug(m.group(2))}">{inline(m.group(2))}</h{n}>'); continue
        m = re.match(r"[-*]\s+(.*)", s) or re.match(r"\d+[.)]\s+(.*)", s)
        if m:
            fecha_para()
            novo = "ul" if re.match(r"[-*]\s", s) else "ol"
            if tipo and tipo != novo:
                fecha_lista()
            tipo = novo
            lista.append(m.group(1)); continue
        if s.startswith(">"):
            fecha_para(); fecha_lista()
            saida.append("<blockquote><p>" + inline(s.lstrip("> ")) + "</p></blockquote>"); continue
        fecha_lista()
        para.append(s)
    fecha_para(); fecha_lista()
    return "\n".join(saida)


def ler_posts():
    posts = []
    for arq in sorted((RAIZ / "content/blog").glob("*.md")):
        bruto = arq.read_text()
        m = re.match(r"---\n(.*?)\n---\n(.*)", bruto, flags=re.S)
        if not m:
            raise SystemExit(f"{arq.name}: falta o cabeçalho entre ---")
        meta = {}
        for linha in m.group(1).splitlines():
            if ":" in linha:
                k, v = linha.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        for campo in ("titulo", "descricao", "data", "categoria"):
            if not meta.get(campo):
                raise SystemExit(f"{arq.name}: campo obrigatório ausente: {campo}")
        if not meta.get("slug"):
            meta["slug"] = arq.stem[11:] if re.match(r"\d{4}-\d{2}-\d{2}-", arq.stem) else arq.stem
        meta["data_obj"] = dt.date.fromisoformat(meta["data"])
        meta["corpo"] = m.group(2)
        meta["html"] = markdown(m.group(2))
        meta["palavras"] = len(re.findall(r"\w+", m.group(2)))
        if meta["data_obj"] <= HOJE:  # artigos agendados só aparecem na data
            posts.append(meta)
    posts.sort(key=lambda p: (p["data_obj"], p["slug"]), reverse=True)
    return posts


def matiz_post(p):
    cat = p["categoria"].lower()
    for k, a in AREAS.items():
        if slug(a["nome"]).split("-")[0] in slug(cat):
            return a["matiz"]
    return 205


# ---------------------------------------------------------------- layout
NAV = [("/graduacao/", "Graduação"), ("/pos-graduacao/", "Pós e MBA"), ("/cursos-de-curta-duracao/", "Cursos curtos"), ("/como-ingressar/", "Como ingressar"),
       ("/guia-de-cursos/", "Guia de cursos"), ("/blog/", "Blog")]


def ld_migalhas(itens):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": CFG["dominio"] + u} for i, (n, u) in enumerate(itens)]}


def migalhas(itens):
    partes = []
    for i, (n, u) in enumerate(itens):
        if i == len(itens) - 1:
            partes.append(f'<li aria-current="page">{e(n)}</li>')
        else:
            partes.append(f'<li><a href="{u}">{e(n)}</a></li>')
    return f'<nav class="migalhas" aria-label="Você está em"><ol>{"".join(partes)}</ol></nav>'


def pagina(caminho, titulo, descricao, corpo, ativo="", tipo="website", indexar=True, jsonld=None, trilha=None,
           tem_form=True, head_extra="", whats_msg=None, imagem="/img/og.jpg"):
    url = CFG["dominio"] + caminho
    alvo = "#consultar" if tem_form else "/#consultar"
    itens = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == ativo else "") + f">{t}</a>" for h, t in NAV)
    lds = list(jsonld) if isinstance(jsonld, list) else ([jsonld] if jsonld else [])
    if trilha:
        lds.append(ld_migalhas(trilha))
    ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + "</script>" for x in lds)
    robots = '<meta name="robots" content="index,follow,max-image-preview:large">' if indexar else '<meta name="robots" content="noindex,follow">'
    texto_whats = whats_msg or MSG["geral"]
    fontes = "https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Figtree:wght@400;500;600;700&display=swap"
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<link rel="canonical" href="{url}">
{robots}
<meta property="og:type" content="{tipo}">
<meta property="og:site_name" content="Cruzeiro do Sul Virtual · Polo parceiro">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{CFG['dominio']}{imagem}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="pt_BR">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#00213f">
<link rel="icon" href="/img/favicon.png">
<link rel="alternate" type="application/rss+xml" title="Blog" href="/blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fontes}" media="print" onload="this.media='all'">
<noscript><link rel="stylesheet" href="{fontes}"></noscript>
<link rel="stylesheet" href="/css/site.css?v={VERSAO}">
{head_extra}
<meta name="facebook-domain-verification" content="zshxfdy86jahdqbpsd9qx42ryl4yq2">
<script>document.documentElement.classList.add("js");window.SITE={{gtm:"{CFG['gtm']}",whatsapp:"{CFG['whatsapp']}",v:"{VERSAO}",ano:{ANO}}};</script>
{ld}
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<div class="faixa"><span class="faixa-ponto" aria-hidden="true"></span>{e(CAMP['faixa_topo'])}<a href="{alvo}" data-consulta="faixa">Consultar condições</a></div>
<header class="topo">
  <div class="topo-linha">
    <a class="marca" href="/" aria-label="Página inicial">
      <img src="/img/logo-cruzeiro-virtual-branco.png" alt="Cruzeiro do Sul Virtual" width="510" height="135">
    </a>
    <nav id="menu" class="menu" aria-label="Principal">{itens}<a class="menu-whats" {whats(texto_whats, 'menu')}>WhatsApp {e(CFG['whatsapp_exibicao'])}</a></nav>
    <a class="btn btn-ceu topo-cta" href="{alvo}" data-consulta="topo">Consultar valores</a>
    <button class="menu-botao" type="button" aria-expanded="false" aria-controls="menu"><span class="menu-icone" aria-hidden="true"></span><span class="sr-only">Menu</span></button>
  </div>
</header>
<main id="conteudo">
{corpo}
</main>
<footer class="rodape">
  <div class="rodape-grade">
    <div class="rodape-marca">
      <img src="/img/logo-cruzeiro-virtual-branco.png" alt="Cruzeiro do Sul Virtual" width="190" height="50" loading="lazy">
      <p>{e(CFG['canal'])}. O atendimento é feito pela {e(CFG['responsavel'])}, responsável pelo {e(CFG['polo'])}.</p>
      <p>Este não é o site institucional da universidade. Informações oficiais: <a href="{CFG['site_oficial']}" target="_blank" rel="noopener">cruzeirodosulvirtual.com.br</a>. Credenciamento e situação dos cursos: <a href="{CFG['emec']}" target="_blank" rel="noopener">e-MEC</a>.</p>
    </div>
    <div>
      <h2>Cursos</h2>
      <ul><li><a href="/graduacao/">Graduação</a></li><li><a href="/pos-graduacao/">Pós-graduação</a></li><li><a href="/pos-graduacao/mba/">MBA</a></li><li><a href="/cursos-de-curta-duracao/">Cursos de curta duração</a></li><li><a href="/segunda-graduacao/">Segunda graduação</a></li><li><a href="/transferencia/">Transferência</a></li><li><a href="/guia-de-cursos/">Guia de cursos</a></li></ul>
    </div>
    <div>
      <h2>Atendimento</h2>
      <ul><li><a {whats(texto_whats, 'rodape')}>WhatsApp {e(CFG['whatsapp_exibicao'])}</a></li><li><a href="mailto:{CFG['email']}">{e(CFG['email'])}</a></li><li><a href="/como-ingressar/">Formas de ingresso</a></li><li><a href="/blog/">Blog</a></li><li><a href="/privacidade/">Privacidade e dados</a></li></ul>
    </div>
    <div>
      <h2>{e(CFG['polo'])}</h2>
      <address>{e(CFG['endereco'])}<br><a href="{CFG['mapa']}" target="_blank" rel="noopener">Ver no mapa</a></address>
    </div>
  </div>
  <div class="rodape-fim"><span>© {HOJE.year} {e(CFG['responsavel'])}</span><span>Oferta, formato, duração e valores dependem do curso, da cidade e da turma. Tudo é confirmado antes da matrícula.</span></div>
</footer>
<div class="barra-movel" data-barra>
  <a class="btn btn-ceu" href="{alvo}" data-consulta="barra-movel">Consultar valores</a>
  <a class="btn btn-whats" {whats(texto_whats, 'barra-movel')}>{SVG_WHATS}WhatsApp</a>
</div>
<a class="whats-flutuante" {whats(texto_whats, 'flutuante')} aria-label="Falar pelo WhatsApp">{SVG_WHATS}</a>
<div class="consentimento" id="consentimento" hidden role="region" aria-label="Preferências de cookies">
  <p>Usamos cookies de medição e anúncios para entender o que funciona no site. Você escolhe. <a href="/privacidade/">Saiba mais</a>.</p>
  <div class="acoes"><button class="btn btn-noite" type="button" data-consentimento="aceito">Aceitar</button><button class="btn btn-linha" type="button" data-consentimento="recusado">Só o necessário</button></div>
</div>
<script src="/js/site.js?v={VERSAO}" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- blocos
def formulario(curso="", nivel="", intencao="", titulo="Quanto custa o seu próximo passo?",
               texto="Escolha seu curso e receba informações sobre mensalidades, formas de ingresso e condições disponíveis."):
    return f"""
<div class="form-painel" id="consultar">
  <span id="inscricao" class="ancora"></span>
  <h2 class="form-titulo">{e(titulo)}</h2>
  <p class="form-texto">{e(texto)}</p>
  <form id="form-lead" class="form-lead" novalidate data-intencao="{e(intencao)}">
    <div data-etapa="1">
      <div class="campo"><label for="f-nome">Seu nome</label><input id="f-nome" name="nome" autocomplete="name" required maxlength="100"><span class="erro-campo" data-erro="nome"></span></div>
      <div class="campo"><label for="f-whats">WhatsApp com DDD</label><input id="f-whats" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" required maxlength="20" placeholder="(11) 99999-9999"><span class="erro-campo" data-erro="whatsapp"></span></div>
      <div class="campo"><label for="f-email">E-mail</label><input id="f-email" name="email" type="email" inputmode="email" autocomplete="email" required maxlength="120" placeholder="voce@email.com"><span class="erro-campo" data-erro="email"></span></div>
      <div class="campo campo-curso"><label for="f-curso">Curso de interesse</label>
        <input id="f-curso" name="curso" value="{e(curso)}" maxlength="160" autocomplete="off" placeholder="Digite e escolha na lista" data-sugestoes="preencher" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="f-curso-lista">
        <ul class="sugestoes" id="f-curso-lista" role="listbox" hidden></ul>
        <label class="marcar"><input type="checkbox" name="indeciso" value="sim"> Ainda não decidi</label>
        <span class="erro-campo" data-erro="curso"></span>
      </div>
      <input type="hidden" name="nivel" value="{e(nivel)}">
      <div class="armadilha" aria-hidden="true"><label>Não preencha<input name="site" tabindex="-1" autocomplete="off"></label></div>
      <label class="aceite"><input type="checkbox" name="aceite" value="sim" required><span>Autorizo o contato pelo WhatsApp e por e-mail sobre cursos e condições. Posso cancelar quando quiser. <a href="/privacidade/">Como usamos seus dados</a>.</span></label>
      <span class="erro-campo" data-erro="aceite"></span>
      <button class="btn btn-ceu btn-largo" type="submit">Quero consultar minha mensalidade</button>
      <p class="status" role="status" aria-live="polite"></p>
    </div>
    <div data-etapa="2" hidden>
      <p class="confirmado" tabindex="-1"><strong>Pedido recebido.</strong> A equipe vai chamar você no WhatsApp com os valores do curso escolhido.</p>
      <a class="btn btn-whats btn-largo" href="#" target="_blank" rel="noopener" data-local="pos-envio" data-whats-pos>{SVG_WHATS}Continuar no WhatsApp agora</a>
      <fieldset class="complemento"><legend>Quer adiantar o atendimento? <span>Opcional</span></legend>
        <div class="campo"><label for="f-cidade">Cidade e estado</label><input id="f-cidade" name="cidade" autocomplete="address-level2" maxlength="80" placeholder="Ex.: Campinas, SP"></div>
        <div class="campo"><label for="f-momento">Seu momento</label><select id="f-momento" name="momento"><option value="">Prefiro contar na conversa</option><option>Primeira graduação</option><option>Segunda graduação (já tenho diploma)</option><option>Transferência de outra faculdade</option><option>Pós-graduação ou MBA</option><option>Voltar a estudar depois de um tempo</option></select></div>
        <button class="btn btn-linha btn-largo" type="button" data-enviar-complemento>Enviar informações</button>
        <p class="status" role="status" aria-live="polite" data-status-complemento></p>
      </fieldset>
    </div>
  </form>
</div>"""


def secao_form(curso="", nivel="", intencao="", titulo="Quanto custa o seu próximo passo?", texto=None, lado=None):
    texto = texto or "Escolha seu curso e receba informações sobre mensalidades, formas de ingresso e condições disponíveis."
    lado = lado or f"""<ul class="garantias">
        <li><strong>Sem compromisso.</strong> Você recebe os valores e decide depois.</li>
        <li><strong>Pelo WhatsApp.</strong> Uma pessoa da equipe responde, não um robô de vendas.</li>
        <li><strong>Para todo o Brasil.</strong> A equipe confirma a oferta do curso e o local das atividades presenciais na sua cidade, quando houver.</li>
      </ul>
      <p class="nota">Prefere falar agora? <a {whats(msg_curso(curso) if curso else MSG['valores'], 'form-lado')}>Chame no WhatsApp {e(CFG['whatsapp_exibicao'])}</a></p>"""
    return f"""
<section class="consulta" aria-labelledby="consulta-titulo">
  <div class="consulta-fundo" aria-hidden="true">{SVG_ESTRELA}</div>
  <div class="wrap consulta-grade">
    <div class="consulta-lado"><p class="sobretitulo" id="consulta-titulo">Consulta de valores</p>{lado}</div>
    {formulario(curso, nivel, intencao, titulo, texto)}
  </div>
</section>"""


def item_curso(c, mostrar_area=True):
    area = AREAS[c["area"]]["nome"]
    busca = f'{c["nome"]} {area} {c["formacao"]}'
    tags = f'<span class="tag">{e(c["formacao"])}</span><span class="tag tag-{mod_chave(c)}">{e(modalidade(c))}</span>'
    if mostrar_area:
        tags += f'<span class="tag tag-area">{e(area)}</span>'
    return (f'<li class="item-curso" data-area="{c["area"]}" data-formacao="{slug(c["formacao"])}" data-modalidade="{mod_chave(c)}" '
            f'data-nivel="{c["nivel"]}" data-busca="{e(busca)}"><a class="item-nome" href="{c["url"]}">{e(c["nome"])}</a>'
            f'<span class="item-tags">{tags}</span><button class="item-consultar" type="button" data-consultar="{e(c["nome"])}" data-nivel="{c["nivel"]}">Consultar mensalidade</button></li>')


def explorador(itens=None, nivel_fixo="", titulo_lista="Resultados", inicial_formacao=""):
    """Filtro de cursos. Sem itens, carrega /dados/cursos.json (home). Com itens, filtra o HTML já impresso."""
    areas_usadas = sorted({c["area"] for c in (itens or TODOS)}, key=lambda k: AREAS[k]["nome"])
    op_area = "".join(f'<option value="{k}">{e(AREAS[k]["nome"])}</option>' for k in areas_usadas)
    formacoes = sorted({c["formacao"] for c in (itens or TODOS)})
    op_form = "".join(f'<option value="{slug(f)}"' + (" selected" if slug(f) == inicial_formacao else "") + f'>{e(f)}</option>' for f in formacoes)
    niveis = "" if nivel_fixo else """<div class="segmentos" role="group" aria-label="Nível">
        <button type="button" data-nivel-filtro="" aria-pressed="true">Todos</button>
        <button type="button" data-nivel-filtro="graduacao" aria-pressed="false">Graduação</button>
        <button type="button" data-nivel-filtro="pos" aria-pressed="false">Pós-graduação</button>
        <button type="button" data-nivel-filtro="mba" aria-pressed="false">MBA</button></div>"""
    modal = ""
    if nivel_fixo != "pos":
        modal = '<div class="filtro"><label for="fx-mod">Modalidade</label><select id="fx-mod" data-filtro="modalidade"><option value="">Todas</option><option value="ead">EAD</option><option value="semi">Semipresencial</option></select></div>'
    lista = "".join(item_curso(c) for c in itens) if itens else ""
    fonte = "dom" if itens else "json"
    return f"""
<div class="explorador" data-explorador data-fonte="{fonte}" data-nivel-fixo="{nivel_fixo}">
  <div class="explorador-filtros">
    <div class="filtro filtro-busca"><label for="fx-q">Buscar curso</label><span class="busca-campo">{SVG_BUSCA}<input id="fx-q" type="search" data-filtro="q" placeholder="Ex.: dados, professor, gestão, saúde" autocomplete="off"></span></div>
    {niveis}
    <div class="filtro"><label for="fx-area">Área</label><select id="fx-area" data-filtro="area"><option value="">Todas as áreas</option>{op_area}</select></div>
    <div class="filtro"><label for="fx-form">Formação</label><select id="fx-form" data-filtro="formacao"><option value="">Todas</option>{op_form}</select></div>
    {modal}
  </div>
  <p class="contagem" aria-live="polite" data-contagem></p>
  <ul class="lista-cursos" data-resultados aria-label="{e(titulo_lista)}">{lista}</ul>
  <button class="btn btn-linha mostrar-mais" type="button" data-mais hidden>Mostrar mais cursos</button>
  <div class="vazio" data-vazio hidden><p><strong>Nenhum curso com esses filtros.</strong> Tente outra palavra ou <a {whats('Olá! Não encontrei meu curso no site. Vocês podem consultar para mim?', 'busca-vazia')}>pergunte para a equipe no WhatsApp</a>.</p></div>
  <noscript><p>Veja a lista completa em <a href="/graduacao/">Graduação</a> e <a href="/pos-graduacao/">Pós-graduação</a>.</p></noscript>
</div>"""


def faq(lista):
    itens = "".join(f"<details><summary>{e(p)}</summary><p>{e(r)}</p></details>" for p, r in lista)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in lista]}
    return f'<div class="faq">{itens}</div>', ld


FAQ = {
    "valor": ("Quanto custa a mensalidade?", "O valor depende do curso, da forma de ingresso e da campanha do momento. Para não publicar um número que pode estar desatualizado, a equipe informa o valor exato do seu curso pelo WhatsApp, antes de qualquer compromisso."),
    "diploma": ("O diploma EAD vale o mesmo que o presencial?", "Pela legislação brasileira, o diploma de um curso a distância reconhecido pelo MEC tem a mesma validade do presencial, e ele não traz a modalidade em destaque. Você pode conferir a situação de cada curso no e-MEC."),
    "presencial": ("Vou precisar ir ao polo?", "Depende do curso. Alguns têm estágio, aulas práticas ou avaliações presenciais previstas na matriz. Antes da matrícula, a equipe informa o que vale para o seu curso e onde essas atividades acontecem."),
    "cidade": ("Moro em outra cidade ou estado. Posso estudar?", "Pode pedir atendimento de qualquer lugar do Brasil. A equipe verifica se o curso está disponível para a sua região e, quando houver atividades presenciais, indica o polo mais adequado e faz o encaminhamento se for preciso."),
    "tempo": ("Quanto tempo por dia preciso estudar?", "Não existe um número fixo. No EAD você organiza os horários, mas precisa cumprir os prazos de atividades e avaliações do calendário. Quem reserva um horário fixo na semana costuma ter mais facilidade."),
    "comecar": ("Como começo?", "Você pede a consulta no formulário ou no WhatsApp. A equipe confirma curso, forma de ingresso e valores, faz a inscrição no processo seletivo com você e acompanha até a matrícula."),
    "inicio": ("Quando começam as aulas?", "As turmas de 2027 começam a partir de fevereiro. A data exata depende do curso e da forma de ingresso, e a equipe informa junto com os valores."),
    "documentos": ("Quais documentos preciso?", "Na graduação, documento de identidade (RG ou CNH) e certificado de conclusão do ensino médio. Na segunda graduação, na transferência e na pós entram também o diploma ou o histórico. A equipe confirma a lista do seu caso."),
    "pagamento": ("Como pago a matrícula?", "Depois da aprovação, o pagamento da matrícula é feito no portal da Cruzeiro do Sul Virtual, por Pix, cartão ou boleto. A equipe envia o link e explica cada passo."),
    "nao_sei": ("Ainda não sei o que estudar. Vocês ajudam?", "Sim. O guia de cursos do site sugere áreas a partir dos seus interesses, e a equipe conversa com você sobre as opções do catálogo, sem compromisso."),
}


def cards_posts(posts, n=None):
    sel = posts[:n] if n else posts
    if not sel:
        return '<p class="nota">Os primeiros artigos chegam em breve.</p>'
    return '<ul class="posts">' + "".join(
        f'<li><article class="post-card"><div class="post-arte">{arte(p["slug"], matiz_post(p))}</div>'
        f'<p class="post-cat">{e(p["categoria"])}</p><h3><a href="/blog/{p["slug"]}/">{e(p["titulo"])}</a></h3>'
        f'<p class="post-desc">{e(p["descricao"])}</p><p class="post-data"><time datetime="{p["data"]}">{data_br(p["data_obj"])}</time></p></article></li>'
        for p in sel) + "</ul>"


def cartao_curso(c):
    cont = c["conteudo"]
    return f"""<li class="cartao-curso">
  <a class="cartao-arte" href="{c['url']}" tabindex="-1" aria-hidden="true">{arte_curso(c)}</a>
  <div class="cartao-corpo">
    <p class="cartao-nivel">{'Graduação' if c['nivel'] == 'graduacao' else 'Pós-graduação'}</p>
    <h3><a href="{c['url']}">{e(c['nome'])}</a></h3>
    <p class="cartao-chamada">{e(cont['chamada'])}</p>
    <dl class="fatos"><div><dt>Formação</dt><dd>{e(c['formacao'])}</dd></div><div><dt>Modalidade</dt><dd>{e(modalidade(c))}</dd></div>
      <div><dt>Duração</dt><dd>{e(duracao(c))}</dd></div><div><dt>Condições</dt><dd>Campanha {ANO}</dd></div></dl>
    <div class="cartao-acoes"><a class="btn btn-noite" href="{c['url']}">Conhecer curso</a><button class="btn btn-linha" type="button" data-consultar="{e(c['nome'])}" data-nivel="{c['nivel']}">Consultar mensalidade</button></div>
  </div>
</li>"""


def jornadas_html():
    itens = [
        ("/graduacao/", "Quero começar minha graduação", "Bacharelado, licenciatura ou tecnólogo, para quem terminou o ensino médio.", "graduacao"),
        ("/pos-graduacao/", "Quero fazer uma pós-graduação", "Especializações para aprofundar a área em que você já atua.", "pos"),
        ("/pos-graduacao/mba/", "Quero fazer um MBA", f"{len(MBAS)} MBAs em gestão, tecnologia, finanças, pessoas e saúde.", "mba"),
        ("/segunda-graduacao/", "Quero uma segunda graduação", "Já tem diploma? Veja como funciona o ingresso e o aproveitamento.", "segunda"),
        ("/transferencia/", "Quero transferir minha faculdade", "Continue de onde parou, com análise do seu histórico.", "transferencia"),
        ("/cursos-de-curta-duracao/", "Quero um curso rápido", "Profissionalizantes, aperfeiçoamento e cursos curtos, de 2 a 10 meses.", "curta"),
        ("/guia-de-cursos/", "Ainda não sei o que estudar", "Responda cinco perguntas e veja áreas e cursos que combinam com você.", "orientacao"),
    ]
    lis = "".join(f'<li><a class="jornada" href="{u}" data-jornada="{k}"><span class="jornada-no" aria-hidden="true"></span>'
                  f'<span class="jornada-texto"><strong>{e(t)}</strong><span>{e(d)}</span></span>{SVG_SETA}</a></li>' for u, t, d, k in itens)
    return f'<ul class="jornadas" data-trajetoria>{lis}</ul>'


INGRESSO = [
    ("Vestibular", "Para quem concluiu o ensino médio.", "Você faz a inscrição com a equipe, realiza a prova online e recebe o resultado. Com a aprovação, segue para a matrícula."),
    ("Nota do Enem", "Para quem fez o Enem.", "A nota pode ser usada no processo seletivo, conforme as regras vigentes. A equipe confirma quais edições são aceitas no seu caso."),
    ("Segunda graduação", "Para quem já tem diploma de curso superior.", "O ingresso usa o seu diploma. Alguns cursos têm trilhas para diplomados, e disciplinas já cursadas podem ser analisadas para aproveitamento."),
    ("Transferência", "Para quem estuda em outra instituição.", "Você continua o curso aqui. O histórico passa por análise, e a equipe informa quais disciplinas podem ser aproveitadas."),
    ("Pós-graduação", "Para quem concluiu a graduação.", "A inscrição pede o diploma ou o certificado de conclusão do curso superior. A equipe informa os documentos de cada curso."),
]


def ingresso_html(classe=""):
    lis = "".join(f'<li><span class="via-no" aria-hidden="true"></span><h3>{e(t)}</h3><p class="via-quem">{e(q)}</p><p>{e(c)}</p></li>' for t, q, c in INGRESSO)
    return f'<ol class="vias {classe}" data-vias>{lis}</ol>'


def campanha_html():
    if not CAMP.get("ativa"):
        return ""
    itens = "".join(f"<li>{e(i)}</li>" for i in CAMP["itens"])
    return f"""
<section class="campanha" id="condicoes" aria-labelledby="campanha-titulo">
  <div class="campanha-luz" aria-hidden="true"></div>
  <svg class="campanha-estrela" viewBox="0 0 200 200" aria-hidden="true"><ellipse cx="100" cy="104" rx="96" ry="30" transform="rotate(-18 100 104)" fill="none" stroke="#2fb4ea" stroke-width="3" stroke-dasharray="320 140"/><polygon points="{pontos_estrela(100, 104, 80, 32)}" fill="none" stroke="#fff" stroke-width="3" stroke-linejoin="round"/></svg>
  <div class="wrap campanha-grade">
    <div>
      <p class="selo">{e(CAMP['selo'])}</p>
      <h2 id="campanha-titulo">{e(CAMP['titulo'])}</h2>
      <p class="campanha-texto">{e(CAMP['texto'])}</p>
      <a class="btn btn-ceu" href="#consultar" data-consulta="campanha">{e(CAMP['cta'])}</a>
    </div>
    <div class="campanha-lista"><p>Na consulta você recebe</p><ul>{itens}</ul></div>
  </div>
</section>"""


def quiz_html():
    dados = {"areas": {k: {"nome": a["nome"], "resumo": a["resumo"]} for k, a in AREAS.items()}, "perguntas": AREAS_CFG["quiz"]}
    return f"""
<div class="guia" data-guia>
  <div class="guia-inicio" data-guia-inicio>
    <p class="guia-passos">5 perguntas rápidas. Sem cadastro.</p>
    <button class="btn btn-ceu" type="button" data-guia-comecar>Começar o guia</button>
    <p class="nota">É um guia de interesses para abrir a conversa, não um teste vocacional ou psicológico.</p>
  </div>
  <div class="guia-palco" data-guia-palco hidden aria-live="polite"></div>
  <noscript><p>O guia precisa de JavaScript. Se preferir, <a {whats(MSG['orientacao'], 'guia-noscript')}>converse com a equipe no WhatsApp</a>.</p></noscript>
  <script type="application/json" id="guia-dados">{json.dumps(dados, ensure_ascii=False)}</script>
</div>"""


def experiencia_html():
    pilares = [
        ("Flexibilidade", "Você estuda nos horários que cabem na sua rotina, respeitando os prazos do calendário do curso."),
        ("Plataforma digital", "Aulas, materiais e atividades ficam no ambiente virtual, acessível pelo computador ou pelo celular."),
        ("Organização dos estudos", "O calendário mostra prazos de atividades e avaliações, para você planejar a semana."),
        ("Atendimento", "A equipe do polo acompanha pelo WhatsApp da inscrição à matrícula, e depois dela."),
        ("Suporte acadêmico", "Canais da instituição para dúvidas de conteúdo e da rotina acadêmica."),
        ("Desenvolvimento profissional", "Conteúdos ligados à prática da área escolhida, para aplicar no trabalho."),
    ]
    n = len(pilares)
    nos = ""
    for i in range(n):
        ang = math.radians(-90 + i * 360 / n)
        x, y = 200 + 150 * math.cos(ang), 200 + 150 * math.sin(ang)
        nos += f'<g class="orbita-no" style="--i:{i}"><circle cx="{x:.0f}" cy="{y:.0f}" r="7"/><circle class="orbita-halo" cx="{x:.0f}" cy="{y:.0f}" r="16"/></g>'
    lis = "".join(f'<li style="--i:{i}"><h3>{e(t)}</h3><p>{e(d)}</p></li>' for i, (t, d) in enumerate(pilares))
    return f"""
<section class="ritmo" aria-labelledby="ritmo-titulo">
  <div class="wrap ritmo-grade">
    <div class="ritmo-visual" aria-hidden="true">
      <svg viewBox="0 0 400 400" class="orbita">
        <circle class="orbita-anel" cx="200" cy="200" r="150"/><circle class="orbita-anel fino" cx="200" cy="200" r="102"/><circle class="orbita-anel fino" cx="200" cy="200" r="190"/>
        <g class="orbita-giro"><circle class="orbita-luz" cx="200" cy="50" r="5"/></g>
        {nos}
        <polygon points="{pontos_estrela(200, 204, 54, 22)}" class="orbita-estrela"/>
      </svg>
    </div>
    <div>
      <h2 id="ritmo-titulo">A faculdade que acompanha o seu ritmo.</h2>
      <p class="secao-intro">Estudar a distância é decidir quando e onde estudar, sem perder o apoio de quem conhece o caminho.</p>
      <ul class="pilares">{lis}</ul>
    </div>
  </div>
</section>"""


# ---------------------------------------------------------------- páginas
def home(posts):
    perguntas, ld_faq = faq([FAQ[k] for k in ("valor", "diploma", "presencial", "cidade", "tempo", "inicio", "documentos", "pagamento")])
    org = {"@context": "https://schema.org", "@type": "EducationalOrganization", "name": CFG["nome"], "url": CFG["dominio"],
           "description": CFG["canal"], "email": CFG["email"], "telephone": "+" + CFG["whatsapp"],
           "address": {"@type": "PostalAddress", "streetAddress": CFG["rua"], "addressLocality": CFG["cidade"], "addressRegion": CFG["uf"], "addressCountry": "BR"}}
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Cruzeiro do Sul Virtual · Polo parceiro", "url": CFG["dominio"] + "/"}
    palavras = ["carreira", "conhecimento", "crescimento", "oportunidades"]
    rot = "".join(f'<span{" class=atual" if i == 0 else ""}>{p}</span>' for i, p in enumerate(palavras))
    atalhos = "".join(f'<a href="{c["url"]}">{e(c["nome"])}</a>' for c in [next(x for x in GRAD if x["chave"] == k) for k in ("administracao-bacharelado", "pedagogia-licenciatura", "analise-e-desenvolvimento-de-sistemas-tecnologo")])
    destaques = "".join(cartao_curso(c) for c in DESTAQUES)
    corpo = f"""
<section class="abertura" aria-labelledby="abertura-titulo">
  <canvas class="ceu" data-ceu aria-hidden="true"></canvas>
  <div class="abertura-foto" aria-hidden="true">
    <picture>
      <source type="image/avif" srcset="/img/estudante-noite-480.avif 480w, /img/estudante-noite-734.avif 734w, /img/estudante-noite-1080.avif 1080w" sizes="(max-width: 760px) 100vw, 48vw">
      <source type="image/webp" srcset="/img/estudante-noite-480.webp 480w, /img/estudante-noite-734.webp 734w, /img/estudante-noite-1080.webp 1080w" sizes="(max-width: 760px) 100vw, 48vw">
      <img src="/img/estudante-noite-734.jpg" alt="" width="734" height="918" fetchpriority="high" decoding="async">
    </picture>
  </div>
  <div class="abertura-estrela" aria-hidden="true">
    <video class="estrela-video" data-video-movimento src="/img/estrela-marca.mp4" poster="/img/estrela-marca-poster.jpg" width="840" height="748" muted loop playsinline preload="auto"></video>
  </div>
  <div class="wrap abertura-grade">
    <div class="abertura-texto">
      <p class="selo"><span class="selo-ponto" aria-hidden="true"></span>{e(CAMP['selo'])}</p>
      <h1 id="abertura-titulo">Seu futuro começa com a escolha de hoje.</h1>
      <p class="rotativo-linha"><span aria-hidden="true">Uma escolha que abre espaço para mais </span><span class="rotativo" aria-hidden="true">{rot}</span><span class="sr-only">Uma escolha que abre espaço para mais carreira, conhecimento, crescimento e oportunidades.</span></p>
      <p class="abertura-lead">Graduação, pós-graduação e MBA com a flexibilidade que sua rotina precisa e o apoio que você merece para chegar mais longe.</p>
      <div class="abertura-acoes">
        <a class="btn btn-ceu" href="#explorar">Encontre seu curso</a>
        <a class="btn btn-vidro" href="#consultar" data-consulta="hero">Consulte valores e condições</a>
      </div>
    </div>
  </div>
  <div class="wrap">
    <form class="busca-hero" role="search" action="/graduacao/" data-busca-hero>
      <label for="busca-hero">O que você quer estudar?</label>
      <div class="busca-hero-campo">
        {SVG_BUSCA}
        <input id="busca-hero" name="q" type="search" placeholder="Digite um curso, profissão ou área" autocomplete="off" data-sugestoes="navegar" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="busca-hero-lista">
        <button class="btn btn-noite" type="submit">Buscar</button>
        <ul class="sugestoes" id="busca-hero-lista" role="listbox" hidden></ul>
      </div>
      <p class="busca-atalhos"><span>Exemplos:</span>{atalhos}<a href="/pos-graduacao/mba/">MBA</a></p>
    </form>
  </div>
</section>

<section class="explorar" id="explorar" aria-labelledby="explorar-titulo">
  <div class="wrap">
    <div class="cabeca cabeca-linha">
      <h2 id="explorar-titulo">Explore o catálogo.</h2>
      <p>{len(TODOS)} cursos entre graduação, pós-graduação e MBA. Filtre por nível, área, formação e modalidade. Procura algo mais rápido? Veja os <a href="/cursos-de-curta-duracao/">cursos de curta duração</a>.</p>
    </div>
    {explorador()}
  </div>
</section>

<section class="proximo" aria-labelledby="proximo-titulo">
  <div class="wrap proximo-grade">
    <div class="proximo-cabeca">
      <h2 id="proximo-titulo">Qual é o seu próximo passo?</h2>
      <p>Cada momento tem um caminho de entrada diferente. Escolha o seu e veja o que vale para você.</p>
      <figure class="proximo-foto">
        <picture><source type="image/avif" srcset="/img/estudante-noite-480.avif"><source type="image/webp" srcset="/img/estudante-noite-480.webp"><img src="/img/estudante-noite-480.jpg" alt="Estudante assistindo a uma aula no notebook, à noite, em casa" width="480" height="600" loading="lazy" decoding="async"></picture>
      </figure>
    </div>
    {jornadas_html()}
  </div>
</section>

<section class="destaques" aria-labelledby="destaques-titulo">
  <div class="wrap">
    <div class="cabeca cabeca-linha">
      <h2 id="destaques-titulo">Cursos para começar a explorar.</h2>
      <p>Uma seleção do catálogo com página completa. Os outros cursos estão no <a href="#explorar">buscador</a>.</p>
    </div>
  </div>
  <div class="carrossel" data-carrossel>
    <ul class="trilho" tabindex="0" aria-label="Cursos em destaque. Use as setas para navegar.">{destaques}</ul>
    <div class="wrap carrossel-nav"><button type="button" class="seta" data-anterior aria-label="Cursos anteriores"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button><span class="carrossel-progresso" aria-hidden="true"><span data-progresso></span></span><button type="button" class="seta" data-proximo aria-label="Próximos cursos"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div>
  </div>
</section>

{experiencia_html()}

{campanha_html()}

<section class="guia-secao" id="guia" aria-labelledby="guia-titulo">
  <div class="wrap guia-grade">
    <div>
      <h2 id="guia-titulo">Encontre um curso que combina com você.</h2>
      <p class="secao-intro">Responda cinco perguntas sobre o que você gosta e o que quer agora. O guia mostra áreas e cursos do catálogo para você conhecer e, se quiser, conversar com um consultor.</p>
    </div>
    {quiz_html()}
  </div>
</section>

<section class="ingresso" aria-labelledby="ingresso-titulo">
  <div class="wrap">
    <div class="cabeca cabeca-linha">
      <h2 id="ingresso-titulo">Cinco formas de entrar.</h2>
      <p>Regras, documentos e prazos podem mudar a cada processo seletivo. A equipe confirma tudo antes da matrícula. <a href="/como-ingressar/">Ver detalhes</a></p>
    </div>
    {ingresso_html()}
  </div>
</section>


{secao_form()}

<section class="blog-secao" aria-labelledby="blog-titulo">
  <div class="wrap">
    <div class="cabeca cabeca-linha"><h2 id="blog-titulo">Para decidir com mais clareza.</h2><p>Artigos sobre cursos, áreas, carreira e o dia a dia de quem estuda a distância. <a href="/blog/">Ver todos</a></p></div>
    {cards_posts(posts, 3)}
  </div>
</section>

<section class="duvidas" aria-labelledby="duvidas-titulo">
  <div class="wrap duvidas-grade">
    <div><h2 id="duvidas-titulo">Antes de decidir.</h2><p>As perguntas que mais ouvimos no atendimento. Não achou a sua? <a {whats('Olá! Tenho uma dúvida sobre os cursos.', 'faq')}>Pergunte no WhatsApp</a>.</p></div>
    {perguntas}
  </div>
</section>
"""
    head = ('<link rel="preload" as="image" type="image/avif" imagesrcset="/img/estudante-noite-480.avif 480w, /img/estudante-noite-734.avif 734w, /img/estudante-noite-1080.avif 1080w" '
            'imagesizes="(max-width: 760px) 100vw, 48vw" fetchpriority="high">')
    return pagina("/", "Faculdade EAD: graduação, pós e MBA | Cruzeiro do Sul Virtual",
                  f"Graduação, pós-graduação e MBA EAD da Cruzeiro do Sul Virtual, com atendimento para todo o Brasil. Matrículas {ANO} abertas: consulte mensalidade e formas de ingresso.",
                  corpo, jsonld=[org, site_ld, ld_faq], head_extra=head)


def cabeca_pagina(trilha, titulo, lead, acoes="", arte_svg=""):
    return f"""
<section class="cabeca-pagina">
  <div class="cabeca-arte" aria-hidden="true">{arte_svg}</div>
  <div class="wrap">
    {migalhas(trilha)}
    <h1>{e(titulo)}</h1>
    <p class="cabeca-lead">{e(lead)}</p>
    {acoes}
  </div>
</section>"""


def pagina_catalogo(nivel):
    if nivel == "graduacao":
        itens, caminho = GRAD, "/graduacao/"
        trilha = [("Início", "/"), ("Graduação", caminho)]
        titulo_h1 = "Graduação EAD"
        lead = f"{len(itens)} bacharelados, licenciaturas e cursos tecnólogos para começar, recomeçar ou mudar de área. Escolha o seu e consulte a mensalidade."
        titulo = f"Graduação EAD: {len(itens)} cursos superiores | Cruzeiro do Sul Virtual"
        desc = f"Catálogo com {len(itens)} cursos de graduação a distância da Cruzeiro do Sul Virtual: bacharelado, licenciatura e tecnólogo. Atendimento para todo o Brasil."
        faq_itens = [FAQ["valor"], FAQ["diploma"], FAQ["presencial"], FAQ["documentos"],
                     ("Qual a diferença entre tecnólogo, bacharelado e licenciatura?", "O tecnólogo é mais curto e focado em uma área de atuação. O bacharelado tem formação mais ampla. A licenciatura prepara para dar aulas na educação básica. Os três são cursos superiores.")]
        extra = f"""<div class="aviso-bloco"><h2>Formação pedagógica para graduados</h2><p>Para quem já é graduado e quer lecionar: programas em {e(', '.join(CURSOS['formacao_pedagogica'][:8]).lower())} e outras áreas. <a {whats('Olá! Quero saber sobre formação pedagógica para graduados.', 'formacao-pedagogica')}>Consultar no WhatsApp</a>.</p></div>"""
        msg = MSG["graduacao"]
        form = secao_form(nivel="graduacao")
        inicial = ""
    elif nivel == "pos":
        itens, caminho = POS, "/pos-graduacao/"
        trilha = [("Início", "/"), ("Pós-graduação", caminho)]
        titulo_h1 = "Pós-graduação e MBA EAD"
        lead = f"{len(itens) - len(MBAS)} especializações e {len(MBAS)} MBAs em gestão, educação, saúde, direito, engenharia e tecnologia."
        titulo = f"Pós-graduação EAD e MBA online: {len(itens)} cursos | Cruzeiro do Sul Virtual"
        desc = f"{len(itens)} cursos de pós-graduação lato sensu e MBA a distância da Cruzeiro do Sul Virtual. Consulte mensalidade e condições para {ANO}."
        faq_itens = [("Quem pode fazer pós-graduação?", "A pós-graduação lato sensu, que inclui especializações e MBAs, é para quem já concluiu um curso superior. Alguns cursos têm pré-requisitos de formação."),
                     ("Qual a diferença entre MBA e especialização?", "Os dois são pós-graduação lato sensu. O MBA é voltado à gestão e aos negócios. A especialização aprofunda uma área de conhecimento específica."),
                     FAQ["valor"], FAQ["comecar"]]
        extra = '<div class="aviso-bloco"><h2>Procura algo mais rápido?</h2><p>Também há cursos profissionalizantes, de aperfeiçoamento e cursos curtos, de 2 a 10 meses. <a href="/cursos-de-curta-duracao/">Ver cursos de curta duração</a>.</p></div>'
        msg = MSG["pos"]
        form = secao_form(nivel="pos")
        inicial = ""
    else:  # mba
        itens, caminho = MBAS, "/pos-graduacao/mba/"
        trilha = [("Início", "/"), ("Pós-graduação", "/pos-graduacao/"), ("MBA", caminho)]
        titulo_h1 = "MBA online"
        lead = f"{len(itens)} MBAs a distância para quem quer crescer em gestão, liderança, finanças, dados e tecnologia."
        titulo = f"MBA online: {len(itens)} cursos EAD | Cruzeiro do Sul Virtual"
        desc = f"{len(itens)} MBAs EAD da Cruzeiro do Sul Virtual em gestão, pessoas, finanças, projetos, dados e tecnologia. Consulte mensalidade e condições."
        faq_itens = [("Quem pode fazer MBA?", "Quem já concluiu um curso superior, em qualquer área. O MBA é uma pós-graduação lato sensu voltada à gestão."),
                     ("MBA serve para quem não é da área de administração?", "Sim. Muitos MBAs são procurados por profissionais de tecnologia, saúde, educação e engenharia que assumem funções de gestão."),
                     FAQ["valor"], FAQ["comecar"]]
        extra = ""
        msg = MSG["mba"]
        form = secao_form(nivel="pos", intencao="mba")
        inicial = ""
    perguntas, ld_faq = faq(faq_itens)
    nivel_fixo = "graduacao" if nivel == "graduacao" else "pos"
    acoes = f'<div class="cabeca-acoes"><a class="btn btn-ceu" href="#consultar" data-consulta="catalogo">Consultar valores</a><a class="btn btn-vidro" {whats(msg, "catalogo-topo")}>{SVG_WHATS}Falar no WhatsApp</a></div>'
    corpo = f"""
{cabeca_pagina(trilha, titulo_h1, lead, acoes, arte(caminho, 205, 'arte arte-cabeca'))}
<section class="secao-catalogo"><div class="wrap">
  {explorador(itens, nivel_fixo, titulo_h1, inicial)}
  {extra}
  <p class="nota">Catálogo do polo atualizado em {MESES[HOJE.month - 1]} de {HOJE.year}. Duração, formato e oferta de cada curso dependem da turma e da sua cidade e são confirmados na consulta.</p>
</div></section>
{form}
<section class="duvidas"><div class="wrap duvidas-grade"><div><h2>Perguntas frequentes</h2></div>{perguntas}</div></section>
"""
    lista_ld = {"@context": "https://schema.org", "@type": "ItemList", "name": titulo_h1, "numberOfItems": len(itens),
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": CFG["dominio"] + c["url"], "name": c["nome"]} for i, c in enumerate(itens)]}
    return caminho, pagina(caminho, titulo, desc, corpo, ativo="/graduacao/" if nivel == "graduacao" else "/pos-graduacao/",
                           jsonld=[ld_faq, lista_ld], trilha=trilha, whats_msg=msg)


CURTA_URL = "/cursos-de-curta-duracao/"


def pagina_curta():
    trilha = [("Início", "/"), ("Cursos de curta duração", CURTA_URL)]
    grupos = [
        ("profissionalizantes", "Profissionalizantes", "Cursos voltados a uma função do dia a dia de trabalho, como auxiliar administrativo, jurídico ou de logística."),
        ("aperfeicoamento", "Aperfeiçoamento", "Cursos para aprofundar uma área de atuação."),
        ("cursos_curtos", "Cursos curtos", "Temas específicos para estudar em poucos meses, organizados por área."),
    ]
    total = sum(len(CURSOS.get(g, [])) for g, _, _ in grupos)

    def item(c):
        prazo = prazo_meses(c)
        return (f'<li data-n="{e(c["nome"])}"><span class="cc-nome">{e(c["nome"])}</span>'
                f'{f"<span class=cc-prazo>{e(prazo)}</span>" if prazo else ""}'
                f'<button class="cc-botao" type="button" data-consultar="{e(c["nome"])}">Consultar</button></li>')

    def faixa(lista):
        m = sorted({n for c in lista for n in c["meses"]})
        return (f"{m[0]} a {m[-1]} meses" if len(m) > 1 else f"{m[0]} meses") if m else ""

    blocos = ""
    for chave, nome, texto in grupos:
        lista = CURSOS.get(chave, [])
        if not lista:
            continue
        if chave == "cursos_curtos":
            areas = collections.OrderedDict()
            for c in sorted(lista, key=lambda c: (c["area"], slug(c["nome"]))):
                areas.setdefault(c["area"], []).append(c)
            corpo_lista = "".join(f'<details class="cc-area" data-cc-grupo><summary>{e(a)} <span>{len(v)} cursos</span></summary><ul class="cc-lista">{"".join(item(c) for c in v)}</ul></details>'
                                  for a, v in areas.items())
        else:
            corpo_lista = f'<ul class="cc-lista" data-cc-grupo>{"".join(item(c) for c in sorted(lista, key=lambda c: slug(c["nome"])))}</ul>'
        blocos += (f'<section class="cc-bloco" id="{slug(nome)}" data-cc-bloco><div class="cc-cabeca"><h2>{e(nome)}</h2>'
                   f'<p class="cc-meta">{len(lista)} cursos · {e(faixa(lista))}</p></div><p>{e(texto)}</p>{corpo_lista}</section>')
    perguntas, ld_faq = faq([
        ("Esses cursos são pós-graduação?", "Não. A pós-graduação e o MBA ficam em uma página própria. Aqui estão os cursos de aperfeiçoamento, os profissionalizantes e os cursos curtos do catálogo do polo."),
        ("Preciso ter graduação para fazer?", "Depende do curso. A equipe informa os pré-requisitos de cada um na consulta."),
        ("Quanto custa?", "O valor depende do curso e da campanha do momento. A equipe informa o valor e as condições pelo WhatsApp, antes de qualquer compromisso."),
        ("Recebo certificado?", "A equipe informa, para o curso escolhido, como funciona a conclusão e o certificado."),
    ])
    acoes = f'<div class="cabeca-acoes"><a class="btn btn-ceu" href="#consultar" data-consulta="curta-topo">Consultar valores</a><a class="btn btn-vidro" {whats(MSG["curta"], "curta-topo")}>{SVG_WHATS}Falar no WhatsApp</a></div>'
    atalhos = "".join(f'<a href="#{slug(n)}">{e(n)}</a>' for g, n, _ in grupos if CURSOS.get(g))
    corpo = f"""
{cabeca_pagina(trilha, "Cursos de curta duração", f"{total} cursos profissionalizantes, de aperfeiçoamento e cursos curtos, de 2 a 10 meses, para aprender algo novo ou se atualizar na sua área.", acoes, arte(CURTA_URL, 160, 'arte arte-cabeca'))}
<section class="secao-catalogo"><div class="wrap">
  <div class="cc-ferramentas">
    <label class="cc-busca"><span class="sr-only">Buscar curso de curta duração</span><input type="search" placeholder="Buscar curso pelo nome" data-cc-filtro autocomplete="off"></label>
    <nav class="cc-atalhos" aria-label="Tipos de curso">{atalhos}</nav>
  </div>
  <p class="cc-vazio" data-cc-vazio hidden>Nenhum curso com esse nome. Tente outra palavra ou <a href="#consultar">fale com a equipe</a>.</p>
  {blocos}
  <p class="nota">Catálogo do polo atualizado em {MESES[HOJE.month - 1]} de {HOJE.year}. Oferta, valores, pré-requisitos e certificado de cada curso são confirmados na consulta.</p>
</div></section>
{secao_form(intencao="curta-duracao", titulo="Quer fazer um curso de curta duração?", texto="Escolha o curso e receba informações sobre valores e condições.")}
<section class="duvidas"><div class="wrap duvidas-grade"><div><h2>Perguntas frequentes</h2></div>{perguntas}</div></section>
"""
    titulo = f"Cursos de curta duração: {total} cursos EAD | Cruzeiro do Sul Virtual"
    desc = f"{total} cursos de curta duração da Cruzeiro do Sul Virtual: profissionalizantes, aperfeiçoamento e cursos curtos de 2 a 10 meses. Consulte valores."
    return pagina(CURTA_URL, titulo, desc, corpo, ativo=CURTA_URL, jsonld=[ld_faq], trilha=trilha, whats_msg=MSG["curta"])


def pagina_curso(c):
    area = AREAS[c["area"]]
    cont = c["conteudo"]
    nivel_nome = "Graduação" if c["nivel"] == "graduacao" else "Pós-graduação"
    cat_url = "/graduacao/" if c["nivel"] == "graduacao" else "/pos-graduacao/"
    trilha = [("Início", "/"), (nivel_nome, cat_url), (c["nome"], c["url"])]
    msg = msg_curso(c["nome"])
    if cont:
        apresentacao = f"<p>{e(cont['resumo'])}</p>"
        temas = "".join(f"<li>{e(t)}</li>" for t in cont["temas"])
        bloco_temas = f'<h2>O que você vai estudar</h2><p class="nota">Temas que costumam fazer parte da formação na área. A matriz curricular oficial é enviada pela equipe junto com os valores.</p><ul class="lista-temas">{temas}</ul>'
        mercado = f"<p>{e(cont['mercado'])}</p>"
        chamada = cont["chamada"]
    else:
        apresentacao = (f"<p>{e(c['nome'])} é um curso de {e(nivel_nome.lower())} ({e(c['formacao'].lower())}) da área de {e(area['nome'].lower())} no catálogo da Cruzeiro do Sul Virtual. "
                        f"{e(area['resumo'])}</p><p>A apresentação oficial do curso, com objetivos e matriz curricular, é enviada pela equipe na consulta.</p>")
        bloco_temas = '<h2>O que você vai estudar</h2><p>A matriz curricular oficial deste curso é enviada pela equipe junto com os valores, para você ver disciplina por disciplina antes de decidir.</p>'
        mercado = f"<p>A atuação depende da formação e do registro profissional exigido para cada função. A equipe pode indicar onde consultar as regras do conselho da profissão, quando houver.</p>"
        chamada = f"{c['formacao']} em {area['nome'].lower()}."
    atuacao = "".join(f"<li>{e(a)}</li>" for a in area["atuacao"])
    trilhas = ""
    if c["versao_2_0"]:
        durs = " ou ".join(semestres(n) for n in c["versao_2_0"])
        trilhas = f'<div class="aviso-bloco"><h2>Versão 2.0 do curso</h2><p>O catálogo também tem a versão 2.0 de {e(c["nome"])}, com duração de {e(durs)}. A equipe explica quem pode fazer essa versão e o que muda em relação ao curso completo.</p></div>'
    vias = [INGRESSO[i] for i in ((0, 1, 2, 3) if c["nivel"] == "graduacao" else (4,))]
    vias_html = "".join(f"<li><h3>{e(t)}</h3><p>{e(q)} {e(d)}</p></li>" for t, q, d in vias)
    relacionados = [o for o in TODOS if o["area"] == c["area"] and o["nivel"] == c["nivel"] and o["url"] != c["url"]]
    relacionados.sort(key=lambda o: (not o["conteudo"], o["nome"]))
    rel_html = "".join(f'<li><a href="{o["url"]}">{e(o["nome"])}</a><span>{e(o["formacao"])}</span></li>' for o in relacionados[:8])
    perguntas, ld_faq = faq([
        (f"Quanto custa o curso de {c['nome']}?", FAQ["valor"][1]),
        (f"Quanto tempo dura {c['nome']}?", (f"A duração prevista é de {semestres(c['duracao'])}. " if c["duracao"] else
                                              f"O curso tem duas opções de prazo: {prazo_meses(c)}. A equipe explica a diferença entre elas. " if len(c.get("meses") or []) > 1 else
                                              f"A duração prevista é de {prazo_meses(c)}. " if c.get("meses") else "A duração depende da matriz vigente. ")
         + ("O catálogo também tem a versão 2.0 do curso. " if c["versao_2_0"] else "")
         + "Com aproveitamento de disciplinas, o tempo pode mudar: a equipe confirma no seu caso."),
        (f"{c['nome']} tem atividades presenciais?", presencial(c)),
        FAQ["cidade"],
        FAQ["diploma"] if c["nivel"] == "graduacao" else ("Preciso ter graduação para fazer este curso?", "Sim. A pós-graduação lato sensu exige curso superior concluído. Alguns cursos pedem formação em áreas específicas: a equipe confirma no seu caso."),
    ])
    curso_ld = {"@context": "https://schema.org", "@type": "Course", "name": c["nome"], "description": cont["resumo"] if cont else area["resumo"],
                "url": CFG["dominio"] + c["url"], "educationalCredentialAwarded": c["formacao"], "inLanguage": "pt-BR",
                "provider": {"@type": "CollegeOrUniversity", "name": "Cruzeiro do Sul Virtual", "sameAs": CFG["site_oficial"]}}
    curso_ld["hasCourseInstance"] = {"@type": "CourseInstance", "courseMode": "online" if c["ead"] else "blended"}
    corpo = f"""
<section class="curso-topo">
  <div class="curso-arte" aria-hidden="true">{arte_curso(c)}</div>
  <div class="wrap">
    {migalhas(trilha)}
    <p class="curso-nivel">{e(nivel_nome)} · {e(area['nome'])}</p>
    <h1>{e(c['nome'])}</h1>
    <p class="cabeca-lead">{e(chamada)}</p>
    <dl class="curso-fatos">
      <div><dt>Formação</dt><dd>{e(c['formacao'])}</dd></div>
      <div><dt>Modalidade</dt><dd>{e(modalidade(c))}</dd></div>
      <div><dt>Duração</dt><dd>{e(duracao(c))}</dd></div>
      <div><dt>Atividades presenciais</dt><dd>{'Conforme a matriz' if c['ead'] else 'Sim, em parte do curso'}</dd></div>
    </dl>
    <div class="cabeca-acoes"><a class="btn btn-ceu" href="#consultar" data-consulta="curso-topo">Consultar mensalidade</a><a class="btn btn-vidro" {whats(msg, 'curso-topo')}>{SVG_WHATS}Perguntar no WhatsApp</a></div>
  </div>
</section>
<div class="wrap curso-grade" data-curso-visto="{e(c['nome'])}" data-nivel="{c['nivel']}">
  <article class="curso-texto">
    <h2>Sobre o curso</h2>
    {apresentacao}
    {bloco_temas}
    <h2>Onde atuar</h2>
    <ul class="lista-temas">{atuacao}</ul>
    <h2>Mercado de trabalho</h2>
    {mercado}
    <h2>Formato e atividades presenciais</h2>
    <p>{e(presencial(c))}</p>
    <p>O atendimento vale para todo o Brasil. Se você mora longe de {e(CFG['cidade'])}, a equipe confirma a oferta do curso para a sua região e o polo onde acontecem as atividades presenciais, quando houver.</p>
    {trilhas}
    <h2>Formas de ingresso</h2>
    <ul class="vias-curso">{vias_html}</ul>
    <h2>Condições comerciais</h2>
    <p>Mensalidade, bolsas e condições dependem da campanha vigente e da forma de ingresso. Elas não ficam publicadas no site para não ficarem desatualizadas: peça a consulta e a equipe envia os valores do curso de {e(c['nome'])}.</p>
    <h2>Perguntas frequentes</h2>
    {perguntas}
  </article>
  <aside class="curso-lado">
    <div class="lado-caixa"><p class="lado-titulo">Consulte a mensalidade de {e(c['nome'])}</p><a class="btn btn-ceu btn-largo" href="#consultar" data-consulta="curso-lado">Consultar agora</a><a class="btn btn-whats btn-largo" {whats(msg, 'curso-lado')}>{SVG_WHATS}WhatsApp</a></div>
    {f'<div class="lado-caixa"><p class="lado-titulo">Na mesma área</p><ul class="relacionados">{rel_html}</ul></div>' if rel_html else ''}
  </aside>
</div>
{secao_form(curso=c['nome'], nivel=c['nivel'], titulo=f"Quanto custa estudar {c['nome']}?", texto="Deixe seu nome e WhatsApp. A equipe envia mensalidade, formas de ingresso e condições disponíveis para este curso.")}
"""
    titulo = f"{c['nome']} {modalidade(c)}: {c['formacao'].lower()} | Cruzeiro do Sul Virtual".replace("  ", " ")
    desc = f"{c['nome']} ({c['formacao'].lower()}) na Cruzeiro do Sul Virtual: formato, formas de ingresso e consulta de mensalidade para {ANO}, com atendimento para todo o Brasil."
    return pagina(c["url"], titulo, desc, corpo, ativo=cat_url, indexar=bool(cont), jsonld=[curso_ld, ld_faq], trilha=trilha, whats_msg=msg)


def pagina_jornada(tipo):
    if tipo == "segunda":
        caminho, h1 = "/segunda-graduacao/", "Segunda graduação EAD"
        lead = "Já tem diploma? Use a sua formação para entrar em um novo curso superior, com possibilidade de aproveitar disciplinas."
        titulo = "Segunda graduação EAD: como funciona o ingresso | Cruzeiro do Sul Virtual"
        desc = "Como fazer uma segunda graduação EAD na Cruzeiro do Sul Virtual: ingresso com diploma, trilhas para diplomados e aproveitamento de disciplinas."
        texto = f"""<h2>Como funciona</h2><p>Na segunda graduação o ingresso usa o diploma do seu primeiro curso superior. Dependendo do curso, existem trilhas específicas para diplomados e as disciplinas que você já cursou podem ser analisadas para aproveitamento, o que pode reduzir o caminho até o novo diploma.</p>
<h2>Quais cursos aceitam diplomados</h2><p>A equipe confirma, para o curso que você escolher, se há trilha para diplomados e quanto do seu histórico pode ser aproveitado. Veja os cursos no <a href="/graduacao/">catálogo de graduação</a>.</p>
<h2>Formação pedagógica</h2><p>Para graduados que querem dar aulas, há programas de formação pedagógica em {e(', '.join(CURSOS['formacao_pedagogica'][:6]).lower())} e outras áreas.</p>
<h2>Documentos</h2><p>Diploma e histórico do curso superior concluído, documento de identidade e os demais itens que a equipe indicar para o curso escolhido.</p>"""
        faq_itens = [("Posso aproveitar disciplinas da primeira graduação?", "Pode haver aproveitamento, conforme a análise do histórico e a matriz do novo curso. O resultado sai na análise da instituição, e a equipe acompanha o pedido."), FAQ["valor"], FAQ["diploma"], FAQ["cidade"]]
        msg, intencao = MSG["segunda"], "segunda"
    elif tipo == "transferencia":
        caminho, h1 = "/transferencia/", "Transferência de faculdade"
        lead = "Estuda em outra instituição e quer mudar? Continue o seu curso na Cruzeiro do Sul Virtual, com análise do histórico."
        titulo = "Transferência de faculdade para EAD | Cruzeiro do Sul Virtual"
        desc = "Como transferir sua faculdade para a Cruzeiro do Sul Virtual: análise do histórico, aproveitamento de disciplinas e consulta de condições."
        texto = """<h2>Como funciona</h2><p>Na transferência você continua a graduação que começou em outra instituição. O histórico escolar passa por análise, que indica quais disciplinas podem ser aproveitadas e em que ponto do curso você entra.</p>
<h2>Passo a passo</h2><ol><li>Você conta para a equipe o curso, a instituição e quantos semestres cursou.</li><li>A equipe confirma se o curso está disponível e quais documentos enviar.</li><li>O histórico é analisado e você recebe as condições para seguir.</li><li>Com tudo certo, você faz a matrícula e continua os estudos.</li></ol>
<h2>Documentos</h2><p>Histórico escolar da instituição de origem, documento de identidade, certificado do ensino médio e os demais itens que a equipe indicar.</p>
<h2>Trancou o curso há algum tempo?</h2><p>Também é possível conversar. A análise considera o histórico que você tem, mesmo que tenha parado há alguns semestres.</p>"""
        faq_itens = [("Perco o que já cursei?", "Não necessariamente. As disciplinas passam por análise de aproveitamento, conforme a matriz do curso aqui. A equipe informa o resultado antes da matrícula."), FAQ["valor"], FAQ["presencial"], FAQ["cidade"]]
        msg, intencao = MSG["transferencia"], "transferencia"
    else:  # como-ingressar
        caminho, h1 = "/como-ingressar/", "Formas de ingresso"
        lead = "Vestibular, nota do Enem, segunda graduação, transferência ou pós-graduação: veja como entrar no seu caso."
        titulo = "Como ingressar na faculdade EAD: vestibular, Enem e transferência | Cruzeiro do Sul Virtual"
        desc = "Formas de ingresso na Cruzeiro do Sul Virtual: vestibular com prova online, nota do Enem, segunda graduação, transferência e pós-graduação."
        texto = f"""{ingresso_html('vias-pagina')}
<h2>Do primeiro contato à matrícula</h2><ol><li><strong>Consulta.</strong> Você escolhe o curso e recebe valores e condições.</li><li><strong>Inscrição.</strong> A equipe faz a inscrição no processo seletivo com os seus dados.</li><li><strong>Prova ou análise.</strong> Prova online, nota do Enem ou análise de diploma e histórico, conforme a forma de ingresso.</li><li><strong>Matrícula.</strong> Com a aprovação, você paga a matrícula no portal, por Pix, cartão ou boleto, e envia os documentos.</li></ol>
<p class="nota">Regras, documentos e prazos podem mudar a cada processo seletivo. A equipe confirma o que vale para você antes da matrícula.</p>"""
        faq_itens = [FAQ["comecar"], FAQ["documentos"], FAQ["pagamento"], FAQ["inicio"]]
        msg, intencao = MSG["valores"], ""
    trilha = [("Início", "/"), (h1, caminho)]
    perguntas, ld_faq = faq(faq_itens)
    acoes = f'<div class="cabeca-acoes"><a class="btn btn-ceu" href="#consultar" data-consulta="{tipo}">Consultar condições</a><a class="btn btn-vidro" {whats(msg, tipo)}>{SVG_WHATS}Falar no WhatsApp</a></div>'
    corpo = f"""
{cabeca_pagina(trilha, h1, lead, acoes, arte(caminho, 210, 'arte arte-cabeca'))}
<div class="wrap texto-pagina">{texto}</div>
{secao_form(nivel="graduacao" if tipo != "como-ingressar" else "", intencao=intencao)}
<section class="duvidas"><div class="wrap duvidas-grade"><div><h2>Perguntas frequentes</h2></div>{perguntas}</div></section>"""
    return caminho, pagina(caminho, titulo, desc, corpo, ativo=caminho if caminho in dict(NAV) else "", jsonld=[ld_faq], trilha=trilha, whats_msg=msg)


def pagina_guia():
    trilha = [("Início", "/"), ("Guia de cursos", "/guia-de-cursos/")]
    corpo = f"""
{cabeca_pagina(trilha, "Guia de cursos", "Cinco perguntas sobre interesses e objetivos para descobrir áreas e cursos do catálogo que combinam com você. Sem cadastro para ver o resultado.", "", arte('/guia-de-cursos/', 200, 'arte arte-cabeca'))}
<section class="guia-secao guia-pagina"><div class="wrap">{quiz_html()}</div></section>
{secao_form(titulo="Quer conversar sobre o resultado?", texto="Deixe seu nome e WhatsApp. Um consultor ajuda a comparar os cursos sugeridos, com valores e formas de ingresso.")}"""
    return pagina("/guia-de-cursos/", "Guia de cursos: descubra o que estudar | Cruzeiro do Sul Virtual",
                  "Não sabe qual curso fazer? Responda cinco perguntas e veja áreas e cursos de graduação e pós da Cruzeiro do Sul Virtual que combinam com você.",
                  corpo, ativo="/guia-de-cursos/", trilha=trilha, whats_msg=MSG["orientacao"])


def blog_index(posts):
    trilha = [("Início", "/"), ("Blog", "/blog/")]
    corpo = f"""
{cabeca_pagina(trilha, "Blog", "Cursos, áreas de atuação, carreira e dicas para estudar a distância. Um artigo novo por dia.", "", arte('/blog/', 215, 'arte arte-cabeca'))}
<section class="blog-secao"><div class="wrap">{cards_posts(posts)}</div></section>
{secao_form(titulo="Quer conversar sobre o seu curso?")}"""
    return pagina("/blog/", "Blog: cursos, carreira e estudo EAD | Cruzeiro do Sul Virtual",
                  "Artigos sobre graduação, pós-graduação, MBA, áreas de atuação e como estudar a distância.", corpo, ativo="/blog/", trilha=trilha)


def achar_curso(nome):
    alvo = slug(nome or "")
    return next((c for c in TODOS if slug(c["nome"]) == alvo), None) if alvo else None


def blog_post(p, posts):
    relacionados = [o for o in posts if o["slug"] != p["slug"] and o["categoria"] == p["categoria"]][:3] or [o for o in posts if o["slug"] != p["slug"]][:3]
    nivel = "pos" if re.search(r"(?i)pós|mba|especializa", p["categoria"]) else "graduacao"
    curso = achar_curso(p.get("curso"))
    texto_whats = f"Olá! Li o artigo \"{p['titulo']}\" e quero saber mais" + (f" sobre {curso['nome']}." if curso else ".")
    trilha = [("Início", "/"), ("Blog", "/blog/"), (p["titulo"], f"/blog/{p['slug']}/")]
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["titulo"], "description": p["descricao"],
          "datePublished": p["data"], "dateModified": p.get("atualizado", p["data"]), "inLanguage": "pt-BR",
          "mainEntityOfPage": CFG["dominio"] + f"/blog/{p['slug']}/",
          "author": {"@type": "Organization", "name": f"Equipe {CFG['polo']}"},
          "publisher": {"@type": "Organization", "name": CFG["nome"]}}
    link_curso = f'<p class="artigo-curso">Curso citado: <a href="{curso["url"]}">{e(curso["nome"])}</a></p>' if curso else ""
    corpo = f"""
<article>
<header class="cabeca-pagina cabeca-artigo">
  <div class="cabeca-arte" aria-hidden="true">{arte(p['slug'], matiz_post(p), 'arte arte-cabeca')}</div>
  <div class="wrap"><div class="artigo">
    {migalhas(trilha)}
    <p class="post-cat">{e(p['categoria'])}</p>
    <h1>{e(p['titulo'])}</h1>
    <p class="artigo-meta"><time datetime="{p['data']}">{data_br(p['data_obj'])}</time>, {max(1, round(p['palavras'] / 200))} min de leitura, por Equipe {e(CFG['polo'])}</p>
  </div></div>
</header>
<div class="wrap"><div class="artigo">
  <div class="artigo-corpo">{p['html']}</div>
  {link_curso}
  <aside class="artigo-cta"><h2>{e(p.get('cta', 'Quer saber se esse caminho combina com você?'))}</h2><p>A equipe consulta cursos, turmas e condições para você, sem compromisso.</p>
    <div class="cabeca-acoes"><a class="btn btn-ceu" href="#consultar" data-consulta="artigo">Consultar minha mensalidade</a><a class="btn btn-vidro" {whats(texto_whats, 'artigo')}>{SVG_WHATS}Falar no WhatsApp</a></div></aside>
</div></div>
</article>
<section class="blog-secao"><div class="wrap"><h2>Continue lendo</h2>{cards_posts(relacionados)}</div></section>
{secao_form(curso=curso['nome'] if curso else '', nivel=curso['nivel'] if curso else nivel)}"""
    return pagina(f"/blog/{p['slug']}/", f"{p['titulo']} | Blog Cruzeiro do Sul Virtual", p["descricao"], corpo, ativo="/blog/", tipo="article",
                  jsonld=ld, trilha=trilha, whats_msg=texto_whats)


def privacidade():
    corpo = f"""
<section class="pagina-simples"><div class="wrap"><div class="artigo"><div class="artigo-corpo">
<h1>Privacidade e uso dos seus dados</h1>
<p>Este site é mantido pela {e(CFG['responsavel'])}, responsável pelo atendimento do {e(CFG['polo'])}, polo parceiro da {e(CFG['marca'])}.</p>
<h2>O que coletamos</h2>
<p>Quando você pede uma consulta, recebemos nome, WhatsApp e curso de interesse. Se você quiser, também e-mail, cidade e o seu momento acadêmico. Registramos ainda a página em que você entrou no site, a página do pedido e os parâmetros de campanha do link que você usou.</p>
<h2>Para que usamos</h2>
<ul><li>Responder ao seu pedido de informações pelo WhatsApp e por e-mail.</li><li>Enviar conteúdos e condições sobre cursos de graduação e pós-graduação, em uma sequência de e-mails que você pode cancelar a qualquer momento pelo link no rodapé de cada mensagem.</li><li>Entender quais campanhas trazem interessados.</li></ul>
<h2>Onde os dados ficam</h2>
<p>Os pedidos são registrados na planilha de atendimento da equipe e, quando há e-mail, na nossa ferramenta de e-mail marketing (Builderall). O atendimento pelo WhatsApp usa a plataforma de atendimento do polo.</p>
<h2>Cookies e medição</h2>
<p>Com a sua autorização, usamos ferramentas de medição e anúncios (Google Tag Manager e as tags configuradas nele). Se você escolher “Só o necessário”, essas ferramentas funcionam sem armazenar cookies de anúncios e de análise. Nome, telefone e e-mail não são enviados para ferramentas de medição.</p>
<h2>Seus direitos</h2>
<p>Você pode pedir acesso, correção ou exclusão dos seus dados, ou cancelar o contato, pelo e-mail <a href="mailto:{CFG['email']}">{e(CFG['email'])}</a> ou pelo WhatsApp {e(CFG['whatsapp_exibicao'])}.</p>
<p class="nota">Atualizado em {data_br(HOJE)}.</p>
</div></div></div></section>"""
    return pagina("/privacidade/", "Privacidade | Cruzeiro do Sul Virtual · Polo parceiro", "Como a equipe do polo usa os dados enviados pelo site.", corpo, tem_form=False)


def obrigado():
    corpo = f"""
<section class="pagina-simples"><div class="wrap"><div class="artigo centro">
<h1>Recebemos seu pedido.</h1>
<p class="cabeca-lead">A equipe vai falar com você pelo WhatsApp com os valores e as condições. Se preferir, continue a conversa agora.</p>
<p><a class="btn btn-whats" {whats('Olá! Acabei de pedir uma consulta no site.', 'obrigado')}>{SVG_WHATS}Continuar no WhatsApp</a></p>
<p><a href="/blog/">Enquanto isso, leia o blog</a></p>
</div></div></section>"""
    return pagina("/obrigado/", "Pedido recebido | Cruzeiro do Sul Virtual", "Recebemos seu pedido.", corpo, indexar=False, tem_form=False)


def nao_encontrada():
    corpo = f"""<section class="pagina-simples"><div class="wrap"><div class="artigo centro"><h1>Página não encontrada</h1><p class="cabeca-lead">O endereço pode ter mudado. Busque o seu curso:</p><p><a class="btn btn-noite" href="/graduacao/">Graduação</a> <a class="btn btn-noite" href="/pos-graduacao/">Pós e MBA</a> <a class="btn btn-linha" href="/guia-de-cursos/">Guia de cursos</a></p></div></div></section>"""
    return pagina("/404", "Página não encontrada | Cruzeiro do Sul Virtual", "Página não encontrada.", corpo, indexar=False, tem_form=False)


# ---------------------------------------------------------------- saída
def escrever(caminho, conteudo):
    destino = SAIDA / caminho.lstrip("/")
    if caminho.endswith("/"):
        destino = destino / "index.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(conteudo)


def dados_busca():
    return {"areas": {k: a["nome"] for k, a in AREAS.items()},
            "cursos": [{"n": c["nome"], "u": c["url"], "f": c["formacao"], "a": c["area"], "k": "g" if c["nivel"] == "graduacao" else "p",
                        "m": 1 if c["ead"] else 0, "s": c["duracao"] or 0, "d": 1 if c["conteudo"] else 0} for c in TODOS]}


def main():
    global VERSAO
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "static", SAIDA)
    h = hashlib.sha1()
    for arq in sorted((RAIZ / "static").rglob("*")):
        if arq.suffix in (".css", ".js"):
            h.update(arq.read_bytes())
    VERSAO = h.hexdigest()[:8]
    posts = ler_posts()
    indexaveis = ["/", "/graduacao/", "/pos-graduacao/", "/pos-graduacao/mba/", "/segunda-graduacao/", "/transferencia/", "/como-ingressar/", "/guia-de-cursos/", CURTA_URL, "/blog/", "/privacidade/"]
    escrever("/", home(posts))
    for nivel in ("graduacao", "pos", "mba"):
        caminho, html_ = pagina_catalogo(nivel)
        escrever(caminho, html_)
    for c in TODOS:
        escrever(c["url"], pagina_curso(c))
    for tipo in ("segunda", "transferencia", "como-ingressar"):
        caminho, html_ = pagina_jornada(tipo)
        escrever(caminho, html_)
    escrever("/guia-de-cursos/", pagina_guia())
    escrever(CURTA_URL, pagina_curta())
    escrever("/blog/", blog_index(posts))
    for p in posts:
        escrever(f"/blog/{p['slug']}/", blog_post(p, posts))
    escrever("/privacidade/", privacidade())
    escrever("/obrigado/", obrigado())
    (SAIDA / "404.html").write_text(nao_encontrada())
    (SAIDA / "dados").mkdir(exist_ok=True)
    (SAIDA / "dados/cursos.json").write_text(json.dumps(dados_busca(), ensure_ascii=False, separators=(",", ":")))

    urls = indexaveis + [c["url"] for c in DESTAQUES] + [f"/blog/{p['slug']}/" for p in posts]
    datas = {f"/blog/{p['slug']}/": p.get("atualizado", p["data"]) for p in posts}
    mapa = "".join(f"<url><loc>{CFG['dominio']}{u}</loc><lastmod>{datas.get(u, HOJE.isoformat())}</lastmod></url>" for u in urls)
    (SAIDA / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{mapa}</urlset>')
    (SAIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {CFG['dominio']}/sitemap.xml\n")
    itens = "".join(f"<item><title>{e(p['titulo'])}</title><link>{CFG['dominio']}/blog/{p['slug']}/</link><guid>{CFG['dominio']}/blog/{p['slug']}/</guid><pubDate>{p['data_obj'].strftime('%a, %d %b %Y')} 09:00:00 -0300</pubDate><description>{e(p['descricao'])}</description></item>" for p in posts[:30])
    (SAIDA / "blog/feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Blog {e(CFG["nome"])}</title><link>{CFG["dominio"]}/blog/</link><description>Artigos sobre cursos e carreira</description><language>pt-br</language>{itens}</channel></rss>')
    print(f"site gerado: {len(posts)} artigos, {len(GRAD)} graduações, {len(POS)} pós ({len(MBAS)} MBAs), {len(DESTAQUES)} cursos indexados, {len(urls)} URLs no sitemap")


if __name__ == "__main__":
    main()
