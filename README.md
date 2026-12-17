# Site Cruzeiro do Sul Virtual · Polo Jaguariúna

Site estático gerado em Python (sem dependências) + função `/api/lead` na Vercel.

## Rodar no Mac
```sh
cd ~/Sites/cruzeiro-virtual
python3 scripts/build.py                 # gera site/
python3 scripts/servidor_local.py        # http://127.0.0.1:8080 (API em modo de teste, nada é enviado)
python3 -m unittest discover -s tests    # testes
```

## Onde editar
| O quê | Arquivo |
|---|---|
| Contatos, campanha da faixa do topo, GTM | `data/site.json` |
| Cursos | planilha → baixar como .xlsx em `fonte/` → `python3 scripts/importar_cursos.py` (lê `fonte/planilha-cursos.json`) |
| Textos das páginas | `scripts/build.py` (funções `home`, `pagina_catalogo`, …) |
| Visual | `static/css/site.css` · comportamento em `static/js/site.js` |
| Artigos | `content/blog/AAAA-MM-DD-slug.md` (regras em `editorial/GUIA-EDITORIAL.md`) |
| Fila de pautas | `editorial/pautas.json` (`python3 scripts/pautas.py proxima`) |
| Envio dos cadastros | `api/lead.py` + variáveis em `.env.example` |

Artigos com data futura só aparecem a partir do dia (o site é reconstruído a cada publicação).

## Cadastros → Builderall
Configure na Vercel (Settings → Environment Variables) as variáveis do `.env.example`. A função envia para a lista do nível escolhido (graduação, pós ou geral) e para a planilha do Apps Script. O visitante só vê “recebemos” quando pelo menos um destino confirma; os logs da função mostram o resultado de cada destino, sem dados pessoais.

## Documentos
[Briefing](briefing-site.md) · [Guia editorial](editorial/GUIA-EDITORIAL.md)

## Redesign 2027 (branch `redesign-2027`)
- Home com 13 seções, buscador com sinônimos (`static/js/busca.js`), guia de cursos (`static/js/guia.js`), céu animado em Canvas (`static/js/ceu.js`), todos carregados sob demanda pelo `static/js/site.js`.
- Uma página por curso (418). Indexadas só as que têm texto em `data/conteudo-cursos.json`.
- Campanha da home editável em `data/campanha.json`; áreas e perguntas do guia em `data/areas.json`.
- Formulário em duas etapas: nome, WhatsApp, curso e autorização; e-mail, cidade e momento são opcionais na segunda etapa. Sem e-mail o cadastro vai só para a planilha; o e-mail, quando chega, entra no Builderall.
- Eventos no dataLayer: `whatsapp_click`, `consulta_mensalidade`, `busca_curso`, `curso_visualizado`, `curso_escolhido`, `form_iniciado`, `formulario_enviado`, `lead_enviado`, `lead_complemento`, `lead_falhou`, `quiz_iniciado`, `quiz_concluido`.
- Ver `direcao-visual.md` e `auditoria-site.md`.
