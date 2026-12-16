"""Servidor local para testar o site e a API sem publicar.

  python3 scripts/servidor_local.py            http://127.0.0.1:8080
Sem BUILDERALL_TOKEN/PLANILHA_WEBHOOK no ambiente, a API responde em modo de teste
(o cadastro é validado e mostrado no terminal, nada é enviado).
"""
import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "api"))
import lead  # noqa: E402


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/lead":
            self.send_error(404); return
        n = int(self.headers.get("Content-Length") or 0)
        try:
            dados = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            dados = None
        if os.environ.get("BUILDERALL_TOKEN") or os.environ.get("PLANILHA_WEBHOOK"):
            status, corpo = lead.processar(dados)
        else:
            def falso(url, corpo, tipo):
                print("[teste] enviaria para", url.split("/create/")[0], corpo[:200])
                return 200, '{"status":"success"}' if "mailingboss" in url else '{"status":"ok"}'
            env = {"BUILDERALL_TOKEN": "teste", "BUILDERALL_LIST_GERAL": "lista-teste", "PLANILHA_WEBHOOK": "https://exemplo.invalid/exec"}
            status, corpo = lead.processar(dados, env=env, post=falso)
        bruto = json.dumps(corpo).encode()
        self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(bruto))); self.end_headers(); self.wfile.write(bruto)

    def send_head(self):
        caminho = Path(self.translate_path(self.path))
        if not caminho.exists() and not self.path.endswith("/") and Path(str(caminho) + ".html").exists():
            self.path += ".html"
        return super().send_head()


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", 8080))
    ThreadingHTTPServer(("127.0.0.1", porta), partial(Handler, directory=str(RAIZ / "site"))).serve_forever()
