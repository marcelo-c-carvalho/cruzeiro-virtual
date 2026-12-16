"""Gera o site estático em site/ a partir de data/, content/blog/ e static/.

Uso: python3 scripts/build.py
Sem dependências externas (Python 3.9+).
"""
import datetime as dt
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "site"
CFG = json.loads((RAIZ / "data/site.json").read_text())
CURSOS = json.loads((RAIZ / "data/cursos.json").read_text())
HOJE = dt.date.today()
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
e = html.escape


def whats(texto, local=""):
    url = f"https://api.whatsapp.com/send?phone={CFG['whatsapp']}&text={quote(texto)}"
    return f'href="{url}" target="_blank" rel="noopener" data-local="{e(local)}"'


def data_br(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


# ---------------------------------------------------------------- markdown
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
            ident = slug(m.group(2))
            saida.append(f'<h{n} id="{ident}">{inline(m.group(2))}</h{n}>'); continue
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


def slug(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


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


# ---------------------------------------------------------------- layout
ICONE_WHATS = '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3zm0 23.4c-2.1 0-4.1-.6-5.9-1.7l-.4-.3-3.8 1.2 1.2-3.7-.3-.4c-1.2-1.8-1.8-3.8-1.8-5.9C5 9.9 9.9 5.2 16 5.2s11 4.7 11 10.6-4.9 10.6-11 10.6zm6-7.9c-.3-.2-2-1-2.3-1.1-.3-.1-.5-.2-.8.2l-1 1.3c-.2.2-.4.2-.7.1-.3-.2-1.4-.5-2.7-1.7-1-.9-1.7-2-1.9-2.3-.2-.3 0-.5.1-.7l.5-.6.3-.6c.1-.2 0-.4 0-.6l-1-2.5c-.3-.7-.6-.6-.8-.6h-.7c-.2 0-.6.1-.9.4-.3.3-1.2 1.2-1.2 2.9s1.2 3.4 1.4 3.6c.2.2 2.4 3.6 5.8 5.1.8.4 1.4.6 1.9.7.8.3 1.6.2 2.2.1.7-.1 2-.8 2.3-1.6.3-.8.3-1.5.2-1.6-.1-.2-.3-.3-.6-.4z"/></svg>'


def pagina(caminho, titulo, descricao, corpo, ativo="", tipo="website", extra_head="", indexar=True, jsonld=None):
    url = CFG["dominio"] + caminho
    nav = [("/graduacao/", "Graduação"), ("/pos-graduacao/", "Pós e MBA"), ("/#como-funciona", "Como funciona"), ("/blog/", "Blog")]
    itens = "".join(f'<a href="{h}"' + (' aria-current="page"' if h == ativo else "") + f">{t}</a>" for h, t in nav)
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False) + "</script>"
    robots = "" if indexar else '<meta name="robots" content="noindex">'
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<link rel="canonical" href="{url}">
{robots}
<meta property="og:type" content="{tipo}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{CFG['dominio']}/img/estudante.jpg">
<meta property="og:locale" content="pt_BR">
<meta name="theme-color" content="#003b71">
<link rel="icon" href="/img/favicon.png">
<link rel="alternate" type="application/rss+xml" title="Blog" href="/blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/css/site.css?v={VERSAO}">
<meta name="facebook-domain-verification" content="zshxfdy86jahdqbpsd9qx42ryl4yq2">
<script>window.SITE={{gtm:"{CFG['gtm']}",whatsapp:"{CFG['whatsapp']}"}};</script>
{extra_head}{ld}
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<div class="faixa"><strong>{e(CFG['campanha'])}</strong></div>
<header class="topo">
  <div class="wrap">
    <a class="marca" href="/" aria-label="{e(CFG['marca'])} — {e(CFG['polo'])}, página inicial">
      <img src="/img/logo-cruzeiro-virtual-branco.png" alt="{e(CFG['marca'])}" width="510" height="135">
      <span>{e(CFG['polo'])}</span>
    </a>
    <button class="menu-botao" aria-expanded="false" aria-controls="menu">Menu</button>
    <nav id="menu" class="menu" aria-label="Principal">{itens}<a class="btn" href="/#inscricao">Quero me inscrever</a></nav>
  </div>
</header>
<main id="conteudo">
{corpo}
</main>
<footer class="rodape">
  <div class="wrap">
    <div class="rodape-grade">
      <div>
        <img src="/img/logo-cruzeiro-virtual-branco.png" alt="{e(CFG['marca'])}" width="190" height="50" loading="lazy">
        <p style="margin-top:14px">Atendimento da equipe do {e(CFG['polo'])}, polo de apoio presencial da {e(CFG['marca'])}.</p>
        <p>{e(CFG['endereco'])}<br><a href="{CFG['mapa']}" target="_blank" rel="noopener">Ver no mapa</a></p>
      </div>
      <div>
        <h2>Cursos</h2>
        <ul><li><a href="/graduacao/">Graduação EAD</a></li><li><a href="/pos-graduacao/">Pós-graduação e MBA</a></li><li><a href="/#segunda-graduacao">Segunda graduação e transferência</a></li><li><a href="/blog/">Blog</a></li></ul>
      </div>
      <div>
        <h2>Fale com a equipe</h2>
        <ul><li><a {whats('Olá! Vim pelo site e quero informações sobre os cursos.', 'rodape')}>WhatsApp {e(CFG['whatsapp_exibicao'])}</a></li><li><a href="mailto:{CFG['email']}">{e(CFG['email'])}</a></li><li><a href="/privacidade/">Privacidade e dados</a></li></ul>
      </div>
    </div>
    <div class="fim"><span>© {HOJE.year} {e(CFG['responsavel'])} · {e(CFG['polo'])}</span><span>Disponibilidade, formato, duração e valores dependem do curso e da turma. Consulte antes da matrícula.</span></div>
  </div>
</footer>
<a class="whats-flutuante" {whats('Olá! Vim pelo site e quero informações sobre os cursos.', 'flutuante')} aria-label="Falar pelo WhatsApp">{ICONE_WHATS}</a>
<div class="consentimento" id="consentimento" hidden role="region" aria-label="Preferências de cookies">
  <p>Usamos cookies de medição e anúncios para entender o que funciona no site. Você escolhe. <a href="/privacidade/">Saiba mais</a>.</p>
  <div class="acoes"><button class="btn escuro" data-consentimento="aceito">Aceitar</button><button class="btn contorno" data-consentimento="recusado">Só o necessário</button></div>
</div>
<script src="/js/site.js?v={VERSAO}" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- blocos
def datalists():
    g = "".join(f'<option value="{e(c["nome"])}">' for c in CURSOS["graduacao"])
    p = "".join(f'<option value="{e(c["nome"])}">' for c in CURSOS["pos"])
    return f'<datalist id="cursos-graduacao">{g}</datalist><datalist id="cursos-pos">{p}</datalist><datalist id="cursos-todos">{g}{p}</datalist>'


def formulario(nivel_padrao="", titulo="Receba as opções e condições do seu curso", texto="Preencha em menos de um minuto. A equipe do Polo Jaguariúna responde pelo WhatsApp e envia os detalhes por e-mail."):
    def op(valor, rotulo):
        marcado = " checked" if valor == nivel_padrao else ""
        return f'<label><input type="radio" name="nivel" value="{valor}"{marcado}> {rotulo}</label>'
    return f"""
<div class="form-caixa">
  <h2>{e(titulo)}</h2>
  <p class="nota">{e(texto)}</p>
  <form id="form-inscricao" novalidate>
    <div class="campo"><label for="f-nome">Como podemos chamar você?</label><input id="f-nome" name="nome" autocomplete="name" required maxlength="100"><span class="erro-campo" data-erro="nome" aria-live="polite"></span></div>
    <div class="duas">
      <div class="campo"><label for="f-whats">WhatsApp com DDD</label><input id="f-whats" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" required maxlength="20" placeholder="(19) 99999-9999"><span class="erro-campo" data-erro="whatsapp" aria-live="polite"></span></div>
      <div class="campo"><label for="f-email">E-mail</label><input id="f-email" name="email" type="email" autocomplete="email" required maxlength="120"><span class="erro-campo" data-erro="email" aria-live="polite"></span></div>
    </div>
    <fieldset class="campo"><legend>O que você procura?</legend><div class="opcoes">{op('graduacao','Graduação')}{op('pos','Pós ou MBA')}{op('indeciso','Ainda não sei')}</div><span class="erro-campo" data-erro="nivel" aria-live="polite"></span></fieldset>
    <div class="campo" data-so-graduacao><label for="f-momento">Qual é o seu momento?</label>
      <select id="f-momento" name="momento"><option value="">Prefiro contar na conversa</option><option>Primeira graduação</option><option>Já tenho diploma (segunda graduação)</option><option>Quero transferir de outra faculdade</option><option>Voltar a estudar depois de um tempo parado</option></select></div>
    <div class="duas">
      <div class="campo"><label for="f-curso">Curso de interesse <span class="nota">(opcional)</span></label><input id="f-curso" name="curso" list="cursos-todos" maxlength="160" placeholder="Digite para buscar"></div>
      <div class="campo"><label for="f-cidade">Cidade <span class="nota">(opcional)</span></label><input id="f-cidade" name="cidade" autocomplete="address-level2" maxlength="80"></div>
    </div>
    <div class="armadilha" aria-hidden="true"><label>Não preencha<input name="site" tabindex="-1" autocomplete="off"></label></div>
    <label class="aceite"><input type="checkbox" name="aceite" value="sim" required><span>Autorizo a equipe do Polo Jaguariúna a usar estes dados para falar comigo pelo WhatsApp e por e-mail sobre cursos e condições. Posso cancelar quando quiser. <a href="/privacidade/">Como usamos seus dados</a>.</span></label>
    <span class="erro-campo" data-erro="aceite" aria-live="polite" style="color:var(--erro);font-size:.85rem"></span>
    <button class="btn escuro" type="submit" style="width:100%">Quero receber as informações</button>
    <p class="status" role="status" aria-live="polite"></p>
    <div class="depois-envio" hidden><a class="btn whats" href="#" target="_blank" rel="noopener" data-local="pos-envio">Continuar no WhatsApp</a></div>
  </form>
  {datalists()}
</div>"""


def catalogo(itens, nivel, areas):
    chips = '<button class="chip" type="button" data-area="todas" aria-pressed="true">Todas</button>' + "".join(
        f'<button class="chip" type="button" data-area="{slug(a)}" aria-pressed="false">{e(a)}</button>' for a in areas)
    lis = []
    for c in itens:
        tags = []
        if nivel == "graduacao":
            tags.append(f'<span class="tag">{e(c["grau"])}</span>')
            if c.get("ead"):
                tags.append('<span class="tag ead">EAD</span>')
            if c.get("trilhas_diplomados"):
                tags.append('<span class="tag dip">Também para diplomados</span>')
        else:
            tags.append(f'<span class="tag">{e(c["tipo"])}</span>')
            tags.append('<span class="tag ead">EAD</span>')
        busca = f'{c["nome"]} {c["area"]} {c.get("grau", c.get("tipo", ""))}'
        lis.append(f'<li class="curso" data-area="{slug(c["area"])}" data-busca="{e(busca)}"><h3>{e(c["nome"])}</h3><div class="meta">{"".join(tags)}</div>'
                   f'<button type="button" data-curso="{e(c["nome"])}" data-nivel="{nivel}">Quero saber mais</button></li>')
    return f"""
<div data-catalogo>
  <div class="filtros">
    <div class="busca"><label class="sr-only" for="busca-{nivel}">Buscar curso</label><input id="busca-{nivel}" type="search" placeholder="Busque pelo nome do curso ou pela área" autocomplete="off"></div>
  </div>
  <div class="chips" role="group" aria-label="Filtrar por área" style="margin-bottom:18px">{chips}</div>
  <p class="contagem" aria-live="polite"></p>
  <ul class="lista-cursos">{''.join(lis)}</ul>
  <div class="vazio" hidden><p><strong>Não encontrou?</strong> O catálogo muda a cada turma. <a class="link" {whats('Olá! Não encontrei meu curso no site. Vocês podem consultar para mim?', 'catalogo-vazio')}>Pergunte para a equipe pelo WhatsApp</a>.</p></div>
</div>"""


FAQ_GERAL = [
    ("Como faço para começar?", "Você deixa seus dados no formulário ou chama a equipe no WhatsApp. A equipe confirma o curso, a forma de ingresso e as condições da turma, faz sua inscrição no processo seletivo e acompanha você até a matrícula."),
    ("Quanto custa a mensalidade?", "O valor depende do curso, da forma de ingresso e das condições da campanha vigente. A equipe informa os valores antes da matrícula, sem compromisso."),
    ("Quais documentos preciso para a matrícula?", "Na graduação, a equipe pede documento de identidade (RG ou CNH) e o certificado de conclusão do ensino médio, que pode ser enviado depois em alguns casos. Para segunda graduação, transferência e pós, entram também o diploma ou o histórico. A equipe confirma a lista do seu caso."),
    ("Como pago a matrícula?", "Depois da aprovação, o pagamento da matrícula é feito no portal da Cruzeiro do Sul, por Pix, cartão ou boleto. A equipe envia o link e explica o passo a passo."),
    ("O curso tem atividades presenciais?", "Depende do curso, da modalidade e da matriz curricular. Alguns cursos têm atividades ou avaliações presenciais. Antes da matrícula, a equipe informa o que vale para o curso escolhido e onde acontece."),
    ("Moro em outra cidade da região. Posso estudar pelo polo?", "Sim, o atendimento é feito pelo WhatsApp e no polo, em Jaguariúna. A equipe verifica a oferta do curso e o local das atividades presenciais, quando houver."),
]


def faq(lista):
    itens = "".join(f"<details><summary>{e(p)}</summary><p>{e(r)}</p></details>" for p, r in lista)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": p, "acceptedAnswer": {"@type": "Answer", "text": r}} for p, r in lista]}
    return f'<div class="faq">{itens}</div>', ld


def cards_posts(posts, n=None):
    sel = posts[:n] if n else posts
    if not sel:
        return '<p class="nota">Os primeiros artigos chegam em breve.</p>'
    return '<ul class="posts">' + "".join(
        f'<li><article class="post-card"><span class="tag">{e(p["categoria"])}</span><h3><a href="/blog/{p["slug"]}/">{e(p["titulo"])}</a></h3><p>{e(p["descricao"])}</p><span class="data">{data_br(p["data_obj"])}</span></article></li>'
        for p in sel) + "</ul>"


# ---------------------------------------------------------------- páginas
def home(posts):
    n_grad = len(CURSOS["graduacao"])
    n_pos = len(CURSOS["pos"])
    perguntas, ld_faq = faq(FAQ_GERAL)
    org = {"@context": "https://schema.org", "@type": "EducationalOrganization", "name": CFG["nome"], "url": CFG["dominio"],
           "email": CFG["email"], "telephone": "+" + CFG["whatsapp"],
           "address": {"@type": "PostalAddress", "streetAddress": "R. Cândido Bueno, 1299, Sala 2", "addressLocality": "Jaguariúna", "addressRegion": "SP", "addressCountry": "BR"}}
    corpo = f"""
<section class="hero">
  <div class="wrap hero-grid">
    <div>
      <span class="selo"><b>★</b> Graduação, pós e MBA EAD com apoio em Jaguariúna</span>
      <h1>O seu próximo passo pode começar <em>em fevereiro</em>.</h1>
      <p class="lead">Estude na Cruzeiro do Sul Virtual com uma equipe perto de você: a gente ajuda a escolher o curso, faz a inscrição com você e acompanha até a matrícula.</p>
      <div class="hero-acoes">
        <a class="btn" href="#inscricao">Quero receber as condições</a>
        <a class="btn contorno" {whats('Olá! Quero ajuda para escolher meu curso.', 'hero')}>Falar no WhatsApp</a>
      </div>
    </div>
    <div class="hero-foto">
      <img src="/img/estudante.jpg" alt="Estudante sorrindo, com notebook" width="734" height="1100" fetchpriority="high">
      <div class="hero-cartao"><strong>Atendimento humano</strong>Equipe do polo no WhatsApp e presencial, no Centro de Jaguariúna.</div>
    </div>
  </div>
  <div class="wrap caminhos">
    <a class="caminho" href="/graduacao/"><span class="num">Graduação</span><h2>Começar ou recomeçar</h2><p>{n_grad} opções entre bacharelados, licenciaturas e tecnólogos no catálogo do polo.</p><span class="ir">Ver cursos de graduação →</span></a>
    <a class="caminho" href="/pos-graduacao/"><span class="num">Pós e MBA</span><h2>Ir além na carreira</h2><p>{n_pos} especializações e MBAs em gestão, educação, saúde, direito, engenharia e tecnologia.</p><span class="ir">Ver pós e MBAs →</span></a>
    <a class="caminho" href="#segunda-graduacao"><span class="num">Já tenho diploma</span><h2>Segunda graduação</h2><p>Consulte trilhas para diplomados e a análise das disciplinas que você já cursou.</p><span class="ir">Entender como funciona →</span></a>
  </div>
</section>

<section class="secao" id="por-que">
  <div class="wrap">
    <div class="cabeca"><span class="olho">Por que estudar com o polo</span><h2>Flexibilidade do EAD, com gente de verdade do seu lado.</h2><p>Quem estuda a distância costuma travar nas mesmas dúvidas: qual curso escolher, como funciona a prova, o que pagar e quando. É para isso que existe o polo.</p></div>
    <div class="grade-3">
      <div class="cartao"><h3>Ajuda para escolher</h3><p>Conversamos sobre o seu objetivo e mostramos as opções do catálogo que fazem sentido, com grau, formato e duração de cada uma.</p></div>
      <div class="cartao"><h3>Inscrição feita com você</h3><p>A equipe preenche a inscrição do processo seletivo com os seus dados e explica cada etapa até o resultado.</p></div>
      <div class="cartao"><h3>Apoio durante o curso</h3><p>Depois da matrícula, o polo continua sendo seu ponto de apoio em Jaguariúna, por WhatsApp ou presencialmente.</p></div>
    </div>
  </div>
</section>

<section class="secao paper" id="como-funciona">
  <div class="wrap">
    <div class="cabeca"><span class="olho">Como funciona</span><h2>Do primeiro contato à matrícula, em quatro etapas.</h2></div>
    <ol class="passos">
      <li><h3>Conversa e escolha</h3><p>Você deixa seus dados ou chama no WhatsApp. A equipe entende o seu momento e apresenta cursos e condições.</p></li>
      <li><h3>Inscrição</h3><p>Fazemos sua inscrição no processo seletivo da Cruzeiro do Sul Virtual com os seus dados.</p></li>
      <li><h3>Prova e resultado</h3><p>Você faz a prova online e recebe o resultado. Quem tem diploma ou nota do Enem pode ter outras formas de ingresso: consulte.</p></li>
      <li><h3>Matrícula</h3><p>Com a aprovação, você paga a matrícula no portal (Pix, cartão ou boleto) e envia o documento de identidade. Pronto para as aulas.</p></li>
    </ol>
    <p class="nota" style="margin-top:18px">Formas de ingresso, documentos e prazos podem variar conforme o curso e a turma. A equipe confirma tudo antes da matrícula.</p>
  </div>
</section>

<section class="secao" id="segunda-graduacao">
  <div class="wrap grade-2">
    <div>
      <span class="olho">Para cada momento</span>
      <h2>Primeira graduação, segunda graduação ou transferência.</h2>
      <p>Não importa se você parou de estudar há anos, já tem um diploma ou quer mudar de faculdade. Cada caso tem um caminho, e a equipe mostra qual é o seu.</p>
      <a class="btn escuro" href="#inscricao">Quero saber qual é o meu caminho</a>
    </div>
    <div class="grade-3" style="grid-template-columns:1fr">
      <div class="cartao"><h3>Primeira graduação</h3><p>Entenda o processo seletivo, escolha entre bacharelado, licenciatura ou tecnólogo e comece com orientação.</p></div>
      <div class="cartao"><h3>Segunda graduação</h3><p>Já tem diploma? Alguns cursos têm trilhas específicas para diplomados, e as disciplinas já cursadas podem ser analisadas.</p></div>
      <div class="cartao"><h3>Transferência</h3><p>Quer trocar de instituição? A equipe orienta sobre a documentação e a análise do seu histórico.</p></div>
    </div>
  </div>
</section>

<section class="secao escura" id="inscricao">
  <div class="wrap grade-2">
    <div>
      <span class="olho">Inscrições 2027</span>
      <h2>O primeiro passo é uma boa conversa.</h2>
      <p>Conte o que você procura. A equipe responde pelo WhatsApp com cursos, valores e condições da turma, e você recebe os detalhes também por e-mail.</p>
      <div class="cartao" style="margin-top:24px"><h3>Seu ponto de apoio em Jaguariúna</h3><p>{e(CFG['endereco'])}<br><a class="link" style="color:#fff" href="{CFG['mapa']}" target="_blank" rel="noopener">Ver localização</a></p></div>
      <p class="nota" style="margin-top:18px">Prefere falar agora? <a class="link" style="color:#fff" {whats('Olá! Quero informações sobre os cursos.', 'inscricao')}>Chame no WhatsApp {e(CFG['whatsapp_exibicao'])}</a>.</p>
    </div>
    {formulario()}
  </div>
</section>

<section class="secao paper" id="blog">
  <div class="wrap">
    <div class="cabeca"><span class="olho">Blog</span><h2>Para decidir com mais clareza.</h2><p>Artigos sobre cursos, áreas, carreira e o dia a dia de quem estuda a distância.</p></div>
    {cards_posts(posts, 3)}
    <p style="margin-top:24px"><a class="link" href="/blog/">Ver todos os artigos</a></p>
  </div>
</section>

<section class="secao" id="duvidas">
  <div class="wrap grade-2">
    <div><span class="olho">Dúvidas frequentes</span><h2>Antes de começar.</h2><p>Não achou sua pergunta? <a class="link" {whats('Olá! Tenho uma dúvida sobre os cursos.', 'faq')}>Pergunte no WhatsApp</a>.</p></div>
    {perguntas}
  </div>
</section>
"""
    return pagina("/", f"{CFG['marca']} em Jaguariúna | Graduação, Pós e MBA EAD",
                  "Graduação, pós-graduação e MBA EAD da Cruzeiro do Sul Virtual com atendimento do Polo Jaguariúna. Inscrições 2027 abertas, com aulas a partir de fevereiro.",
                  corpo, jsonld=[org, ld_faq])


def pagina_catalogo(nivel):
    if nivel == "graduacao":
        itens = CURSOS["graduacao"]
        areas = sorted({c["area"] for c in itens})
        titulo_h1 = "Graduação EAD com apoio do polo."
        lead = "Bacharelados, licenciaturas e cursos tecnólogos para começar, recomeçar ou mudar de área. Encontre o seu e fale com a equipe para consultar a turma, a duração e os valores."
        extra = f"""<div class="cartao" style="margin-top:28px"><h3>Formação pedagógica para graduados</h3><p>Para quem já é graduado e quer lecionar: programas de formação pedagógica em {e(', '.join(CURSOS['formacao_pedagogica'][:8]).lower())} e outras áreas. <a class="link" {whats('Olá! Quero saber sobre formação pedagógica para graduados.', 'formacao-pedagogica')}>Consultar</a>.</p></div>"""
        titulo = "Cursos de graduação EAD | Cruzeiro do Sul Virtual em Jaguariúna"
        desc = f"Catálogo com {len(itens)} cursos de graduação EAD da Cruzeiro do Sul Virtual: bacharelados, licenciaturas e tecnólogos, com atendimento do Polo Jaguariúna."
        faq_itens = [FAQ_GERAL[0], FAQ_GERAL[2], FAQ_GERAL[4],
                     ("Qual a diferença entre tecnólogo, bacharelado e licenciatura?", "O tecnólogo é mais curto e focado em uma área de atuação. O bacharelado tem formação mais ampla. A licenciatura prepara para dar aulas na educação básica. Os três são cursos superiores."),
                     ("Posso fazer uma segunda graduação?", "Sim. Alguns cursos têm trilhas para quem já é diplomado, e a equipe orienta sobre a análise das disciplinas que você já cursou.")]
    else:
        itens = CURSOS["pos"]
        areas = sorted({c["area"] for c in itens})
        titulo_h1 = "Pós-graduação e MBA EAD para o seu próximo nível."
        lead = "Especializações e MBAs em gestão, educação, saúde, direito, engenharia e tecnologia. Escolha a área, encontre o curso e consulte formatos, durações e condições com a equipe."
        extra = ""
        titulo = "Pós-graduação e MBA EAD | Cruzeiro do Sul Virtual em Jaguariúna"
        desc = f"{len(itens)} cursos de pós-graduação e MBA EAD da Cruzeiro do Sul Virtual, com atendimento do Polo Jaguariúna."
        faq_itens = [("Quem pode fazer pós-graduação?", "A pós-graduação lato sensu (especializações e MBAs) é para quem já concluiu um curso superior. Alguns cursos têm pré-requisitos específicos de formação."),
                     ("Qual a diferença entre MBA e especialização?", "Os dois são cursos de pós-graduação lato sensu. O MBA é voltado à gestão e aos negócios; a especialização aprofunda uma área de conhecimento específica."),
                     FAQ_GERAL[1], FAQ_GERAL[0]]
    perguntas, ld_faq = faq(faq_itens)
    corpo = f"""
<section class="artigo-cabeca"><div class="wrap">
  <p class="migalhas"><a href="/">Início</a> › {'Graduação' if nivel == 'graduacao' else 'Pós-graduação e MBA'}</p>
  <h1>{e(titulo_h1)}</h1><p style="max-width:680px;color:var(--muted);font-size:1.1rem">{e(lead)}</p>
  <div class="hero-acoes" style="margin-bottom:0"><a class="btn escuro" href="#inscricao">Consultar valores e condições</a><a class="btn contorno" {whats('Olá! Quero ajuda para escolher meu curso de ' + ('graduação' if nivel == 'graduacao' else 'pós-graduação') + '.', 'catalogo-topo')}>Falar no WhatsApp</a></div>
</div></section>
<section class="secao" style="padding-top:48px"><div class="wrap">
  {catalogo(itens, nivel, areas)}
  {extra}
  <p class="nota" style="margin-top:22px">Catálogo do polo atualizado em dezembro de 2026. A oferta de cada curso, o formato, a duração e as atividades presenciais dependem da turma. Consulte a equipe antes da matrícula.</p>
</div></section>
<section class="secao escura" id="inscricao"><div class="wrap grade-2">
  <div><span class="olho">Fale com a equipe</span><h2>Escolheu? Vamos consultar para você.</h2><p>Deixe seus dados e o curso de interesse. A equipe responde pelo WhatsApp com valores, condições e próximos passos.</p></div>
  {formulario(nivel)}
</div></section>
<section class="secao"><div class="wrap grade-2"><div><span class="olho">Dúvidas</span><h2>Perguntas frequentes.</h2></div>{perguntas}</div></section>
"""
    caminho = "/graduacao/" if nivel == "graduacao" else "/pos-graduacao/"
    lista_ld = {"@context": "https://schema.org", "@type": "ItemList", "name": titulo, "numberOfItems": len(itens),
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": c["nome"]} for i, c in enumerate(itens)]}
    return caminho, pagina(caminho, titulo, desc, corpo, ativo=caminho, jsonld=[ld_faq, lista_ld])


def blog_index(posts):
    corpo = f"""
<section class="artigo-cabeca"><div class="wrap"><p class="migalhas"><a href="/">Início</a> › Blog</p><h1>Blog da Cruzeiro do Sul Virtual em Jaguariúna</h1><p style="max-width:680px;color:var(--muted);font-size:1.1rem">Cursos, áreas de atuação, carreira e dicas para estudar a distância. Um artigo novo por dia.</p></div></section>
<section class="secao" style="padding-top:44px"><div class="wrap">{cards_posts(posts)}</div></section>
<section class="secao escura" id="inscricao"><div class="wrap grade-2"><div><span class="olho">Fale com a equipe</span><h2>Quer conversar sobre o seu curso?</h2><p>Deixe seus dados e a equipe do polo responde pelo WhatsApp.</p></div>{formulario()}</div></section>"""
    return pagina("/blog/", "Blog | Cruzeiro do Sul Virtual em Jaguariúna", "Artigos sobre graduação, pós-graduação, MBA, áreas de atuação e como estudar EAD, pela equipe do Polo Jaguariúna.", corpo, ativo="/blog/")


def blog_post(p, posts):
    relacionados = [o for o in posts if o["slug"] != p["slug"] and o["categoria"] == p["categoria"]][:3] or [o for o in posts if o["slug"] != p["slug"]][:3]
    nivel = "pos" if re.search(r"(?i)pós|mba|especializa", p["categoria"]) else "graduacao"
    curso_cta = p.get("curso", "")
    texto_whats = f"Olá! Li o artigo \"{p['titulo']}\" e quero saber mais" + (f" sobre {curso_cta}." if curso_cta else ".")
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["titulo"], "description": p["descricao"],
          "datePublished": p["data"], "dateModified": p.get("atualizado", p["data"]), "inLanguage": "pt-BR",
          "mainEntityOfPage": CFG["dominio"] + f"/blog/{p['slug']}/",
          "author": {"@type": "Organization", "name": f"Equipe {CFG['polo']}"},
          "publisher": {"@type": "Organization", "name": CFG["nome"]}}
    corpo = f"""
<article>
<header class="artigo-cabeca"><div class="wrap"><div class="artigo">
  <p class="migalhas"><a href="/">Início</a> › <a href="/blog/">Blog</a> › {e(p['categoria'])}</p>
  <h1>{e(p['titulo'])}</h1>
  <p class="meta">{data_br(p['data_obj'])} · {max(1, round(p['palavras'] / 200))} min de leitura · Equipe {e(CFG['polo'])}</p>
</div></div></header>
<div class="wrap"><div class="artigo">
  <div class="artigo-corpo">{p['html']}</div>
  <aside class="artigo-cta"><h2 style="font-size:1.5rem">{e(p.get('cta', 'Quer saber se esse caminho combina com você?'))}</h2><p>A equipe do Polo Jaguariúna consulta cursos, turmas e condições para você, sem compromisso.</p>
    <div class="hero-acoes" style="margin:18px 0 0"><a class="btn" href="/{'pos-graduacao' if nivel == 'pos' else 'graduacao'}/#inscricao">Quero receber as condições</a><a class="btn contorno" style="color:#fff" {whats(texto_whats, 'artigo')}>Falar no WhatsApp</a></div></aside>
</div></div>
</article>
<section class="secao paper"><div class="wrap"><h2>Continue lendo</h2>{cards_posts(relacionados)}</div></section>"""
    return pagina(f"/blog/{p['slug']}/", f"{p['titulo']} | Blog Cruzeiro do Sul Virtual Jaguariúna", p["descricao"], corpo, ativo="/blog/", tipo="article", jsonld=ld)


def privacidade():
    corpo = f"""
<section class="pagina-simples"><div class="wrap"><div class="artigo"><div class="artigo-corpo">
<h1>Privacidade e uso dos seus dados</h1>
<p>Este site é mantido pela {e(CFG['responsavel'])}, responsável pelo atendimento do {e(CFG['polo'])} da {e(CFG['marca'])}.</p>
<h2>O que coletamos</h2>
<p>Quando você preenche o formulário, recebemos nome, WhatsApp, e-mail, cidade, nível e curso de interesse, o seu momento acadêmico (se informado), a página de origem e os parâmetros de campanha do link que você usou.</p>
<h2>Para que usamos</h2>
<ul><li>Responder ao seu pedido de informações pelo WhatsApp e por e-mail.</li><li>Enviar conteúdos e condições sobre cursos de graduação e pós-graduação, em uma sequência de e-mails que você pode cancelar a qualquer momento pelo link no rodapé de cada mensagem.</li><li>Entender quais campanhas trazem interessados.</li></ul>
<h2>Onde os dados ficam</h2>
<p>Os cadastros são registrados na nossa ferramenta de e-mail marketing (Builderall) e na planilha de atendimento da equipe. O atendimento pelo WhatsApp usa a plataforma de atendimento do polo.</p>
<h2>Cookies</h2>
<p>Com a sua autorização, usamos ferramentas de medição e anúncios (Google Tag Manager e as tags configuradas nele). Se você escolher “Só o necessário”, essas ferramentas funcionam sem armazenar cookies de anúncios e de análise.</p>
<h2>Seus direitos</h2>
<p>Você pode pedir acesso, correção ou exclusão dos seus dados, ou cancelar o contato, pelo e-mail <a href="mailto:{CFG['email']}">{e(CFG['email'])}</a> ou pelo WhatsApp {e(CFG['whatsapp_exibicao'])}.</p>
<p class="nota">Atualizado em {data_br(HOJE)}.</p>
</div></div></div></section>"""
    return pagina("/privacidade/", "Privacidade | Cruzeiro do Sul Virtual em Jaguariúna", "Como a equipe do Polo Jaguariúna usa os dados enviados pelo site.", corpo)


def obrigado():
    corpo = f"""
<section class="pagina-simples"><div class="wrap"><div class="artigo" style="text-align:center">
<h1>Recebemos sua inscrição!</h1>
<p style="font-size:1.1rem;color:var(--muted)">A equipe do {e(CFG['polo'])} vai falar com você pelo WhatsApp. Se preferir, continue a conversa agora.</p>
<p><a class="btn whats" {whats('Olá! Acabei de me cadastrar no site.', 'obrigado')}>Continuar no WhatsApp</a></p>
<p><a class="link" href="/blog/">Enquanto isso, leia o nosso blog</a></p>
</div></div></section>"""
    return pagina("/obrigado/", "Inscrição recebida | Cruzeiro do Sul Virtual em Jaguariúna", "Recebemos sua inscrição.", corpo, indexar=False)


def nao_encontrada():
    corpo = """<section class="pagina-simples"><div class="wrap"><div class="artigo" style="text-align:center"><h1>Página não encontrada</h1><p style="color:var(--muted)">O endereço pode ter mudado. Comece pelos cursos:</p><p><a class="btn escuro" href="/graduacao/">Graduação</a> <a class="btn escuro" href="/pos-graduacao/">Pós e MBA</a></p></div></div></section>"""
    return pagina("/404", "Página não encontrada | Cruzeiro do Sul Virtual Jaguariúna", "Página não encontrada.", corpo, indexar=False)


# ---------------------------------------------------------------- saída
def escrever(caminho, conteudo):
    destino = SAIDA / caminho.lstrip("/")
    if caminho.endswith("/"):
        destino = destino / "index.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(conteudo)


def main():
    global VERSAO
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    shutil.copytree(RAIZ / "static", SAIDA)
    import hashlib
    VERSAO = hashlib.sha1(((RAIZ / "static/css/site.css").read_bytes() + (RAIZ / "static/js/site.js").read_bytes())).hexdigest()[:8]
    posts = ler_posts()
    escrever("/", home(posts))
    for nivel in ("graduacao", "pos"):
        caminho, html_ = pagina_catalogo(nivel)
        escrever(caminho, html_)
    escrever("/blog/", blog_index(posts))
    for p in posts:
        escrever(f"/blog/{p['slug']}/", blog_post(p, posts))
    escrever("/privacidade/", privacidade())
    escrever("/obrigado/", obrigado())
    (SAIDA / "404.html").write_text(nao_encontrada())

    urls = ["/", "/graduacao/", "/pos-graduacao/", "/blog/", "/privacidade/"] + [f"/blog/{p['slug']}/" for p in posts]
    datas = {f"/blog/{p['slug']}/": p.get("atualizado", p["data"]) for p in posts}
    mapa = "".join(f"<url><loc>{CFG['dominio']}{u}</loc><lastmod>{datas.get(u, HOJE.isoformat())}</lastmod></url>" for u in urls)
    (SAIDA / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{mapa}</urlset>')
    (SAIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {CFG['dominio']}/sitemap.xml\n")
    itens = "".join(f"<item><title>{e(p['titulo'])}</title><link>{CFG['dominio']}/blog/{p['slug']}/</link><guid>{CFG['dominio']}/blog/{p['slug']}/</guid><pubDate>{p['data_obj'].strftime('%a, %d %b %Y')} 09:00:00 -0300</pubDate><description>{e(p['descricao'])}</description></item>" for p in posts[:30])
    (SAIDA / "blog/feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Blog {e(CFG["nome"])}</title><link>{CFG["dominio"]}/blog/</link><description>Artigos sobre cursos e carreira</description><language>pt-br</language>{itens}</channel></rss>')
    print(f"site gerado: {len(posts)} artigos, {len(CURSOS['graduacao'])} graduações, {len(CURSOS['pos'])} pós")


VERSAO = "dev"
if __name__ == "__main__":
    main()
