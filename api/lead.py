"""Recebe o formulário do site (POST /api/lead) e registra o cadastro.

Destinos (cada um opcional, configurado por variável de ambiente na Vercel):
  1. Builderall Mailing Boss — lista de e-mail para o funil.
     BUILDERALL_TOKEN            token de integração da conta (segredo)
     BUILDERALL_LIST_GRADUACAO   list_uid da lista de interessados em graduação
     BUILDERALL_LIST_POS         list_uid da lista de interessados em pós/MBA
     BUILDERALL_LIST_GERAL       list_uid usada para "ainda não sei" (e se as outras faltarem)
  2. Planilha de atendimento — Web App do Google Apps Script já usado pelas LPs.
     PLANILHA_WEBHOOK            URL /exec do Apps Script

O formulário tem duas etapas: "inicial" (nome, WhatsApp, e-mail, curso) e "complemento" (cidade, momento), que não reenvia ao Builderall.
Sem e-mail, o cadastro vai só para a planilha; o Builderall recebe o contato quando o e-mail chega.
O cadastro é confirmado ao visitante quando pelo menos um destino confirma o recebimento.
Nenhum dado pessoal é gravado em log.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler

BUILDERALL_URL = "https://member.mailingboss.com/integration/index.php/lists/subscribers/create/{token}"
TIMEOUT = 12
ORIGENS = {"https://cruzeiroeadvirtual.com.br", "https://www.cruzeiroeadvirtual.com.br"}


def limpar(valor, maximo):
    texto = re.sub(r"[\x00-\x1f\x7f]", " ", str(valor or "")).strip()[:maximo]
    # evita fórmulas quando o valor cai numa planilha
    return "'" + texto if texto[:1] in ("=", "+", "-", "@") else texto


def validar(dados):
    erros = {}
    nome = limpar(dados.get("nome"), 100)
    email = limpar(dados.get("email"), 120).lower()
    whats = re.sub(r"\D", "", str(dados.get("whatsapp") or ""))
    nivel = dados.get("nivel")
    if len(nome) < 2:
        erros["nome"] = "obrigatório"
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}", email):
        erros["email"] = "inválido"
    if not 10 <= len(whats) <= 13:
        erros["whatsapp"] = "inválido"
    if nivel not in ("graduacao", "pos", "indeciso"):
        erros["nivel"] = "inválido"
    if dados.get("aceite") is not True:
        erros["aceite"] = "obrigatório"
    if erros:
        return None, erros
    if len(whats) in (10, 11):
        whats = "55" + whats
    utm = dados.get("utm") if isinstance(dados.get("utm"), dict) else {}
    lead = {
        "nome": nome,
        "email": email,
        "whatsapp": whats,
        "cidade": limpar(dados.get("cidade"), 80),
        "nivel": nivel,
        "curso": limpar(dados.get("curso"), 160),
        "momento": limpar(dados.get("momento"), 80),
        "pagina": limpar(dados.get("pagina"), 160),
        "entrada": limpar(dados.get("entrada"), 160),
        "intencao": limpar(dados.get("intencao"), 30),
        "etapa": "complemento" if dados.get("etapa") == "complemento" else "inicial",
        "utm": " | ".join(f"{limpar(k, 20)}={limpar(v, 120)}" for k, v in list(utm.items())[:7]),
    }
    return lead, None


def _post(url, corpo, tipo):
    req = urllib.request.Request(url, data=corpo, method="POST", headers={"Content-Type": tipo, "User-Agent": "site-polo/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read(20000).decode("utf-8", "replace")


def lista_builderall(nivel, env):
    chave = {"graduacao": "BUILDERALL_LIST_GRADUACAO", "pos": "BUILDERALL_LIST_POS"}.get(nivel)
    return (env.get(chave) if chave else None) or env.get("BUILDERALL_LIST_GERAL")


def enviar_builderall(lead, env=os.environ, post=_post):
    if not lead["email"]:
        return "sem_email"
    token = env.get("BUILDERALL_TOKEN")
    lista = lista_builderall(lead["nivel"], env)
    if not token or not lista:
        return "nao_configurado"
    primeiro, _, resto = lead["nome"].partition(" ")
    completo = {"email": lead["email"], "list_uid": lista, "firstname": primeiro, "lastname": resto}
    minimo = {"email": lead["email"], "list_uid": lista}
    url = BUILDERALL_URL.format(token=urllib.parse.quote(token, safe=""))
    for campos in (completo, minimo):  # se a API recusar campos extras, tenta só os obrigatórios
        try:
            status, texto = _chamar(post, url, campos)
        except Exception:
            continue
        if 200 <= status < 300 and _sucesso(texto):
            return "ok"
        if "already" in texto.lower() or "exist" in texto.lower():
            return "ok"  # contato já estava na lista
    return "falhou"


def _chamar(post, url, campos):
    return post(url, urllib.parse.urlencode(campos).encode(), "application/x-www-form-urlencoded")


def _sucesso(texto):
    try:
        j = json.loads(texto)
    except ValueError:
        return False
    estado = str(j.get("status", j.get("success", ""))).lower()
    return estado in ("success", "true", "ok", "1")


def enviar_planilha(lead, env=os.environ, post=_post):
    url = env.get("PLANILHA_WEBHOOK")
    if not url:
        return "nao_configurado"
    agora = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M:%S")
    rotulo = {"graduacao": "Graduação EAD", "pos": "Pós-graduação/MBA", "indeciso": "Ainda não sabe"}[lead["nivel"]]
    partes = [f"Site novo — {lead['pagina'] or '/'}"]
    if lead["etapa"] == "complemento":
        partes.append("complemento")
    if lead["intencao"]:
        partes.append(f"intenção={lead['intencao']}")
    if lead["entrada"] and lead["entrada"] != lead["pagina"]:
        partes.append(f"entrada={lead['entrada']}")
    if lead["utm"]:
        partes.append(lead["utm"])
    origem = " | ".join(partes)
    payload = {"data": agora, "origem": origem, "nome": lead["nome"], "whatsapp": lead["whatsapp"], "email": lead["email"],
               "cidade": lead["cidade"], "interesse": rotulo, "curso": lead["curso"] or "Ainda estou escolhendo", "momento": lead["momento"],
               "etapa": lead["etapa"], "entrada": lead["entrada"], "intencao": lead["intencao"]}
    try:
        status, texto = post(url, json.dumps(payload, ensure_ascii=False).encode(), "text/plain;charset=utf-8")
        ok = 200 <= status < 300 and json.loads(texto).get("status") == "ok"
        return "ok" if ok else "falhou"
    except Exception:
        return "falhou"


def processar(dados, env=os.environ, post=_post):
    if not isinstance(dados, dict):
        return 400, {"ok": False, "erro": "formato"}
    if dados.get("site"):  # armadilha para robôs: responde como sucesso e descarta
        return 200, {"ok": True}
    lead, erros = validar(dados)
    if erros:
        return 422, {"ok": False, "erro": "validacao", "campos": erros}
    builderall = "ja_enviado" if lead.get("etapa") == "complemento" else enviar_builderall(lead, env, post)
    destinos = {"builderall": builderall, "planilha": enviar_planilha(lead, env, post)}
    ok = "ok" in destinos.values()
    print(json.dumps({"lead": "recebido" if ok else "falhou", "nivel": lead["nivel"], "etapa": lead["etapa"], "destinos": destinos}))
    return (200 if ok else 502), {"ok": ok, "destinos": destinos}


class handler(BaseHTTPRequestHandler):
    def _responder(self, status, corpo):
        bruto = json.dumps(corpo).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(bruto)))
        self.end_headers()
        self.wfile.write(bruto)

    def do_POST(self):
        origem = self.headers.get("Origin")
        host = self.headers.get("Host", "")
        if origem and origem not in ORIGENS and urllib.parse.urlparse(origem).netloc != host:
            return self._responder(403, {"ok": False, "erro": "origem"})
        tamanho = int(self.headers.get("Content-Length") or 0)
        if tamanho > 8000:
            return self._responder(413, {"ok": False, "erro": "tamanho"})
        try:
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
        except ValueError:
            return self._responder(400, {"ok": False, "erro": "json"})
        status, corpo = processar(dados)
        self._responder(status, corpo)

    def do_GET(self):
        self._responder(405, {"ok": False, "erro": "use POST"})

    def log_message(self, *args):
        pass
