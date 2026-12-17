# Auditoria do redesign (branch redesign-2027), 16/12/2026

Ambiente: servidor local (`scripts/servidor_local.py`, API simulada, nenhum envio real), Chrome headless 2026.

## Resultados
| Verificação | Resultado |
|---|---|
| Build (`python3 scripts/build.py`) | OK: 3 artigos, 126 graduações, 292 pós (48 MBAs), 14 cursos indexados, 27 URLs no sitemap |
| Testes (`python3 -m unittest discover -s tests`) | 19/19 OK |
| Compilação Python (`py_compile`) | OK. Não há tipagem estática nem lint de JS no projeto (sem Node) |
| Rolagem horizontal: 16 rotas × 320, 360, 375, 390, 414, 430, 768, 1024, 1440, 1920 px | Nenhuma |
| Teste de ponta a ponta no navegador (busca, filtros, guia, formulário 2 etapas, menu, WhatsApp, eventos) | 35/35 OK, nenhum erro de JavaScript |
| Dados pessoais no dataLayer | Nenhum (verificado no teste) |
| Links internos e um h1 por página | OK (teste automatizado) |

## Desempenho medido (laboratório, local, sem compressão gzip)
Celular emulado: 390 px, 4G lenta (150 ms, 1,6 Mbps), CPU 4× mais lenta.

| Página | Celular LCP | CLS | Bloqueio | Peso |
|---|---|---|---|---|
| `/` | 1,09 s | 0,000 | 0 ms | 287 KB, 11 req |
| `/graduacao/` | 0,88 s | 0,000 | 0 ms | 260 KB |
| `/graduacao/administracao/` | 0,68 s | 0,000 | 0 ms | 101 KB |
| artigo do blog | 0,69 s | 0,019 | 0 ms | 103 KB |

Não é nota Lighthouse: o Lighthouse não roda neste Mac (sem Node). Rodar o PageSpeed Insights depois que o domínio apontar para a Vercel. INP só existe com dados reais de uso.

## Limitações
- Formulário testado só contra a API simulada; o envio real para Builderall/planilha foi testado antes (16/12) e não foi repetido.
- Leitores de tela não foram testados com usuário real; foram checados rótulos, foco, combobox ARIA e Esc no menu.
