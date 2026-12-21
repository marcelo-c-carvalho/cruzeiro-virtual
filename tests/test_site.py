"""Testes do site. Rodar: python3 -m unittest discover -s tests"""
import json
import re
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "api"))
import lead  # noqa: E402

BOM = {"nome": "Maria da Silva", "email": "maria@exemplo.com", "whatsapp": "(19) 99999-0000", "nivel": "graduacao",
       "aceite": True, "curso": "Logística", "utm": {"utm_source": "instagram"}}
ENV = {"BUILDERALL_TOKEN": "tok", "BUILDERALL_LIST_GRADUACAO": "lg", "BUILDERALL_LIST_POS": "lp",
       "BUILDERALL_LIST_GERAL": "lx", "PLANILHA_WEBHOOK": "https://planilha.invalid/exec"}


class Gravador:
    def __init__(self, respostas):
        self.respostas, self.chamadas = respostas, []

    def __call__(self, url, corpo, tipo):
        self.chamadas.append((url, corpo.decode(), tipo))
        for chave, resp in self.respostas.items():
            if chave in url:
                if isinstance(resp, Exception):
                    raise resp
                return resp
        raise AssertionError("url inesperada " + url)


class TestLead(unittest.TestCase):
    def test_envia_para_lista_certa_e_planilha(self):
        g = Gravador({"mailingboss": (200, '{"status":"success"}'), "planilha": (200, '{"status":"ok"}')})
        status, corpo = lead.processar(dict(BOM), ENV, g)
        self.assertEqual(status, 200)
        self.assertEqual(corpo["destinos"], {"builderall": "ok", "planilha": "ok"})
        url, enviado, _ = g.chamadas[0]
        self.assertIn("/lists/subscribers/create/tok", url)
        self.assertIn("list_uid=lg", enviado)
        self.assertIn("email=maria%40exemplo.com", enviado)
        planilha = json.loads(g.chamadas[1][1])
        self.assertEqual(planilha["whatsapp"], "5519999990000")
        self.assertIn("utm_source=instagram", planilha["origem"])

    def test_pos_usa_lista_de_pos(self):
        g = Gravador({"mailingboss": (200, '{"status":"success"}'), "planilha": (200, '{"status":"ok"}')})
        lead.processar(dict(BOM, nivel="pos"), ENV, g)
        self.assertIn("list_uid=lp", g.chamadas[0][1])

    def test_tenta_campos_minimos_se_recusar(self):
        g = Gravador({"mailingboss": (200, '{"status":"error","error":"unknown field"}'), "planilha": (200, '{"status":"ok"}')})
        status, corpo = lead.processar(dict(BOM), ENV, g)
        self.assertEqual(len([c for c in g.chamadas if "mailingboss" in c[0]]), 2)
        self.assertNotIn("firstname", g.chamadas[1][1])
        self.assertEqual(corpo["destinos"]["builderall"], "falhou")
        self.assertEqual(status, 200)  # planilha recebeu

    def test_falha_total_retorna_502(self):
        g = Gravador({"mailingboss": OSError("rede"), "planilha": OSError("rede")})
        status, corpo = lead.processar(dict(BOM), ENV, g)
        self.assertEqual(status, 502)
        self.assertFalse(corpo["ok"])

    def test_validacao(self):
        status, corpo = lead.processar({"nome": "a", "email": "x", "whatsapp": "1", "nivel": "?", "aceite": False}, ENV, Gravador({}))
        self.assertEqual(status, 422)
        self.assertEqual(set(corpo["campos"]), {"nome", "email", "whatsapp", "nivel", "aceite"})

    def test_sem_email_vai_so_para_planilha(self):
        g = Gravador({"planilha": (200, '{"status":"ok"}')})
        dados = dict(BOM); dados.pop("email")
        status, corpo = lead.processar(dados, ENV, g)
        self.assertEqual(status, 200)
        self.assertEqual(corpo["destinos"], {"builderall": "sem_email", "planilha": "ok"})
        self.assertEqual(len(g.chamadas), 1)

    def test_complemento_marca_origem_sem_reenviar_ao_builderall(self):
        g = Gravador({"mailingboss": (200, '{"status":"success"}'), "planilha": (200, '{"status":"ok"}')})
        status, corpo = lead.processar(dict(BOM, etapa="complemento", entrada="/blog/x/", intencao="mba", pagina="/"), ENV, g)
        self.assertEqual(corpo["destinos"]["builderall"], "ja_enviado")
        self.assertEqual(len(g.chamadas), 1)
        planilha = json.loads(g.chamadas[0][1])
        self.assertEqual(planilha["etapa"], "complemento")
        self.assertIn("complemento", planilha["origem"])
        self.assertIn("intenção=mba", planilha["origem"])
        self.assertIn("entrada=/blog/x/", planilha["origem"])

    def test_robo_descartado(self):
        g = Gravador({})
        status, _ = lead.processar(dict(BOM, site="spam"), ENV, g)
        self.assertEqual((status, g.chamadas), (200, []))

    def test_sem_configuracao_nao_confirma(self):
        status, corpo = lead.processar(dict(BOM), {}, Gravador({}))
        self.assertEqual(status, 502)
        self.assertEqual(corpo["destinos"], {"builderall": "nao_configurado", "planilha": "nao_configurado"})

    def test_formula_em_planilha_neutralizada(self):
        g = Gravador({"mailingboss": (200, '{"status":"success"}'), "planilha": (200, '{"status":"ok"}')})
        lead.processar(dict(BOM, cidade="=HYPERLINK(1)"), ENV, g)
        self.assertTrue(json.loads(g.chamadas[1][1])["cidade"].startswith("'="))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.h1 = [], set(), 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.h1 += 1
        if "id" in a:
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])


class TestBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(RAIZ / "scripts/build.py")], check=True, capture_output=True)

    def test_paginas_e_links_internos(self):
        paginas = list((RAIZ / "site").rglob("*.html"))
        self.assertGreater(len(paginas), 7)
        for p in paginas:
            if "_qa" in p.parts or p.name.startswith("__"):
                continue
            parser = Links()
            parser.feed(p.read_text())
            if p.name != "404.html":
                self.assertEqual(parser.h1, 1, f"{p}: deve ter exatamente um h1")
            for link in parser.links:
                if not link.startswith("/") or link.startswith("//"):
                    continue
                caminho = link.split("#")[0].split("?")[0]
                if caminho.startswith("/api/"):
                    continue
                alvo = RAIZ / "site" / caminho.lstrip("/")
                ok = alvo.is_file() or (alvo / "index.html").is_file()
                self.assertTrue(ok, f"{p.relative_to(RAIZ)}: link quebrado {link}")

    def test_sem_marcadores_pendentes(self):
        for p in (RAIZ / "site").rglob("*.html"):
            texto = p.read_text()
            self.assertNotRegex(texto, r"TODO|PENDENTE|lorem ipsum|\{\{", str(p))

    def test_sitemap_inclui_artigos(self):
        mapa = (RAIZ / "site/sitemap.xml").read_text()
        for arq in (RAIZ / "content/blog").glob("*.md"):
            self.assertIn(f"/blog/{arq.stem[11:]}/", mapa)

    def test_artigos_validos(self):
        r = subprocess.run([sys.executable, str(RAIZ / "scripts/validar_artigo.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_formulario_em_duas_etapas(self):
        home = (RAIZ / "site/index.html").read_text()
        self.assertIn('id="form-lead"', home)
        etapa1 = home.split('data-etapa="1"')[1].split('data-etapa="2"')[0]
        for campo in ("nome", "whatsapp", "email", "curso", "aceite", "indeciso"):
            self.assertIn(f'name="{campo}"', etapa1)
        self.assertIn('name="email"', etapa1)
        self.assertNotIn('name="email"', home.split('data-etapa="2"')[1])
        self.assertIn("Quero consultar minha mensalidade", home)

    def test_curso_pre_selecionado_e_indexacao(self):
        com = (RAIZ / "site/graduacao/administracao/index.html").read_text()
        self.assertIn('name="curso" value="Administração"', com)
        self.assertIn("index,follow", com)
        sem = (RAIZ / "site/graduacao/agronomia/index.html").read_text()
        self.assertIn("noindex,follow", sem)
        self.assertIn("Semipresencial", sem)
        self.assertIn("10 semestres (5 anos)", sem)
        mapa = (RAIZ / "site/sitemap.xml").read_text()
        self.assertIn("/graduacao/administracao/", mapa)
        self.assertNotIn("/graduacao/agronomia/", mapa)

    def test_cursos_de_curta_duracao(self):
        h = (RAIZ / "site/cursos-de-curta-duracao/index.html").read_text()
        self.assertIn("Profissionalizantes", h)
        self.assertIn("Aperfeiçoamento", h)
        self.assertIn('data-consultar="Auxiliar Administrativo"', h)
        self.assertIn("10 meses", h)
        self.assertIn('data-intencao="curta-duracao"', h)
        self.assertIn("/cursos-de-curta-duracao/", (RAIZ / "site/sitemap.xml").read_text())
        pos = (RAIZ / "site/pos-graduacao/index.html").read_text()
        self.assertIn('href="/cursos-de-curta-duracao/"', pos)
        self.assertNotIn("Auxiliar Administrativo", pos)

    def test_titulos_e_descricoes_unicos_nas_indexaveis(self):
        vistos_t, vistos_d = {}, {}
        for p in (RAIZ / "site").rglob("index.html"):
            h = p.read_text()
            if "noindex" in h:
                continue
            t = re.search(r"<title>(.*?)</title>", h).group(1)
            d = re.search(r'<meta name="description" content="(.*?)"', h).group(1)
            self.assertNotIn(t, vistos_t, f"título repetido: {p} e {vistos_t.get(t)}")
            self.assertNotIn(d, vistos_d, f"descrição repetida: {p}")
            vistos_t[t], vistos_d[d] = p, p
            self.assertIn('<link rel="canonical" href="https://cruzeiroeadvirtual.com.br/', h)

    def test_sem_promessas_nem_precos(self):
        proibido = re.compile(r"R\$\s?\d|\d+\s?%|nota [0-9] no MEC|garantid|vagas limitadas|últimas vagas|mais procurad", re.I)
        for p in (RAIZ / "site").rglob("*.html"):
            if p.name.startswith("__"):
                continue
            texto = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", p.read_text(), flags=re.S)
            self.assertIsNone(proibido.search(texto), f"{p}: {proibido.search(texto)}")

    def test_jaguariuna_fora_dos_titulos(self):
        for p in (RAIZ / "site").rglob("index.html"):
            h = p.read_text()
            self.assertNotIn("Jaguariúna", re.search(r"<title>(.*?)</title>", h).group(1), str(p))
            self.assertNotIn("Jaguariúna", re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1), str(p))


if __name__ == "__main__":
    unittest.main()
