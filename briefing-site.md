# Briefing: site novo da Cruzeiro do Sul Virtual (Polo Jaguariúna)

## Objetivo
Trocar o site do Builderall (hoje só iframes de LPs externas) por um site próprio, rápido e indexável, que:
1. gere cadastros com **e-mail + WhatsApp** e os grave nas **listas do Builderall** (funil de e-mail) e na planilha de atendimento já usada pelas LPs;
2. leve o interessado para o WhatsApp da equipe;
3. publique **um artigo por dia** no blog sobre cursos e áreas de graduação e pós.

Medida de sucesso (sem meta numérica): cadastros chegando nas listas certas (graduação × pós), cliques no WhatsApp e artigos publicados diariamente, observáveis no Builderall, na planilha e no GTM.

## Fontes usadas
| Fonte | O que veio dela |
|---|---|
| Site atual (Builderall) | Páginas e URLs antigas, GTM-KC796WX, verificação do Facebook, listas do Mailing Boss, telefones, e-mail |
| LPs atuais (chatgpt.site) | Textos e posicionamento “seu próximo passo”, endereço do polo, paleta azul, fontes Manrope/DM Sans, Apps Script da planilha |
| Planilha “Cursos Cruzeiro Jaguariuna” | 164 linhas de graduação (126 cursos após agrupar), 292 pós/MBA, 37 profissionalizantes |
| Zap Responder (conversas de 2023 a dez/2026) | Fluxo real de venda e objeções (ver abaixo) |

## O que as conversas do Zap mostraram
- Fluxo: bot pergunta se já é aluno → comercial qualifica → inscrição com dados pessoais → prova → aprovado → link do portal SIAA para pagar a matrícula (Pix, cartão ou boleto; o Pix expira rápido) → foto do RG (certificado do ensino médio pode vir depois) → matrícula digital.
- Campanha atual: inscrições 2027 abertas, aulas em fevereiro, “condições especiais da Black da Cruzeiro”.
- Objeções frequentes: “não é o momento / ano que vem”, “não cabe no orçamento”, já aprovado em outra instituição, mensagens de acompanhamento em excesso.
- Etiquetas e pipeline “Captação 2027.1” (Lead → Qualificação → Inscrito → Aprovado → Matriculado → Próximo semestre/Perdido).
- Aplicado no site: etapas reais em “Como funciona”, perguntas frequentes sobre valores, documentos e pagamento, foco em “começar em fevereiro”, CTA para WhatsApp após o cadastro, sem preço publicado.

## Mapa do site
| Página | Propósito | Ação |
|---|---|---|
| `/` | Apresentar o polo, três caminhos (graduação, pós, já tenho diploma), como funciona, formulário, blog, FAQ | Formulário / WhatsApp |
| `/graduacao/` | Catálogo com busca e filtro por área (126 cursos) | “Quero saber mais” preenche o formulário |
| `/pos-graduacao/` | Catálogo de pós e MBA (292 cursos) | Idem |
| `/blog/` e `/blog/<slug>/` | Artigos diários, com CTA no fim | Formulário / WhatsApp |
| `/privacidade/` | Uso dos dados (LGPD) | — |
| `/obrigado/` | Destino das URLs antigas `/tks` | WhatsApp |
URLs antigas do Builderall (`/home`, `/form`, `/bot`, `/inscricao`, `/tks`, etc.) redirecionam no `vercel.json`.

## Integrações
| Integração | Sucesso observável |
|---|---|
| Builderall Mailing Boss (`/api/lead`) | Contato aparece na lista de graduação, pós ou geral conforme a escolha |
| Planilha (Apps Script atual) | Nova linha com origem “Site novo — página” |
| WhatsApp | Link abre conversa com mensagem pronta (curso e nível) |
| GTM-KC796WX | Eventos `lead_enviado`, `whatsapp_click`, `form_iniciado`, `curso_escolhido` no dataLayer; Consent Mode com banner |
| Blog diário | Arquivo novo em `content/blog/` por dia, publicado pela Vercel após push |

## Critérios de aceite
- Formulário valida, envia e confirma só quando um destino confirmou o recebimento; em falha, oferece WhatsApp.
- Site funciona em celular (390 px) e desktop; menu abre e fecha por teclado.
- Nenhum preço, percentual ou promessa publicada sem fonte.
- `python3 -m unittest discover -s tests` passa.

## Pendências
| Pendência | Responsável | Impacto |
|---|---|---|
| Token de integração do Builderall e `list_uid` das listas de graduação, pós e geral (criar as listas se não existirem) | Marcelo | Sem isso os cadastros vão só para a planilha |
| Confirmar se o Apps Script da planilha grava as colunas novas `email` e `momento` | Marcelo | E-mail pode não aparecer na planilha |
| Criar o repositório no GitHub para o blog diário e aprovar a rotina agendada | Marcelo | Sem repositório não há publicação automática |
| Apontar o domínio para a Vercel (DNS) depois de aprovar a prévia | Marcelo | Site novo continua só na URL de teste |
| Significado das categorias da planilha (MAKER, SEDES, Saúde…) — hoje o site só marca “EAD” nos cursos da categoria EAD | Equipe do polo | Formato dos demais cursos fica como “consulte” |
| Logo oficial em SVG (o link usado pelas LPs atuais está quebrado; usamos o PNG do Builderall) | Marcelo | Nitidez do logo |
| Páginas antigas `/teste-vocacional`, `/cursos-livres-gratis`, `/sorteio`, `/empresas` foram redirecionadas; decidir se voltam | Marcelo | Campanhas antigas que usem esses links |
