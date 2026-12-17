# Guia editorial do blog

Este guia vale para quem escreve os artigos, pessoa ou agente automático. A rotina diária segue o passo a passo do final.

## Para quem escrevemos

Pessoas da região de Jaguariúna (e de qualquer cidade, pelo EAD) que pensam em fazer faculdade ou pós e ainda estão decidindo. No atendimento pelo WhatsApp, as dúvidas mais comuns são:

- Qual curso escolher e se ele combina comigo.
- Quanto custa e se cabe no orçamento.
- Se dá para estudar trabalhando.
- Quando começa (hoje: inscrições 2027, aulas a partir de fevereiro).
- Como funcionam a prova, a matrícula e os documentos.
- Segunda graduação, transferência e voltar a estudar depois de anos parado.

Muitos leads somem porque "não é o momento" ou "não cabe no orçamento". O blog ajuda quando mostra, com honestidade, o que o curso oferece e como funciona a rotina de estudo. Ele não pressiona.

## Tom

- Português do Brasil, frases curtas, segunda pessoa ("você").
- Conversa de quem atende no polo: próximo, claro, sem jargão de marketing.
- Cada artigo responde a uma dúvida real. O primeiro parágrafo já diz o que a pessoa vai encontrar.

## O que nunca publicar

O script `scripts/validar_artigo.py` bloqueia boa parte disso, mas a regra vale mesmo quando o script não pega:

- **Preços, descontos, percentuais e mensalidades.** Mudam por turma e campanha. Diga que a equipe informa os valores.
- **Salários, empregabilidade, estatísticas de mercado ou notas do MEC** sem fonte oficial verificável e citada com link.
- **Duração exata, carga horária, polo de prova ou atividades presenciais** de um curso específico. Fale "consulte a duração e o formato com a equipe".
- **Promessas**: emprego garantido, aprovação garantida, "o melhor curso".
- **Depoimentos ou casos de alunos** inventados. Exemplos são sempre hipotéticos e escritos como tal ("quem trabalha em logística costuma...").
- **Exigências legais de profissão** (registro em conselho, regulamentação) sem conferir em fonte oficial. Na dúvida, oriente a pessoa a confirmar.
- Clichês de texto automático: "em resumo", "no mundo atual", "cada vez mais importante", "mergulhar", "jornada única", "não é apenas X, mas também Y", travessões longos (—).

## Formato

- Arquivo `content/blog/AAAA-MM-DD-slug-sem-acentos.md`, slug curto (até 8 palavras).
- Cabeçalho:

```
---
titulo: "Título com até 95 caracteres"
descricao: Resumo de 70 a 170 caracteres para o Google e as redes.
data: AAAA-MM-DD
categoria: Área do catálogo (ex.: Tecnologia, Gestão e negócios, Pós-graduação e MBA, Dicas para estudar EAD)
pauta: id-da-pauta-em-editorial/pautas.json
curso: Nome do curso (quando houver)
cta: Pergunta curta para o bloco final (opcional)
---
```

- 700 a 1.200 palavras (o validador aceita de 500 a 1.600).
- Pelo menos 3 subtítulos `##`. Listas quando ajudarem a leitura.
- Um link para `/graduacao/` ou `/pos-graduacao/` no corpo, com texto descritivo.
- Termine com o próximo passo: separar opções no catálogo e falar com a equipe. O bloco de contato com botão já é inserido pelo site; não repita botões.

## Estrutura sugerida para artigos de curso

1. Abertura: para quem esse curso costuma fazer sentido (2 a 3 frases).
2. O que se estuda: temas e competências gerais da área.
3. Onde atua quem se forma: tipos de empresa, funções e caminhos comuns, sem números.
4. Perfil: sinais de que combina com você e de que talvez não combine.
5. Como é estudar esse curso no EAD: organização da rotina e o que confirmar com a equipe (formato, atividades presenciais, duração).
6. Próximos passos: link para o catálogo e convite para a conversa.

Para pós e MBA, troque o item 3 por "como a pós pode apoiar a carreira" e inclua "quem pode fazer" (exige graduação concluída; alguns cursos pedem formação específica, a confirmar).

## Rotina diária (agente automático)

1. `git pull` na branch `main`.
2. `python3 scripts/pautas.py proxima` mostra a próxima pauta. Se já houver um artigo com a data de hoje em `content/blog/`, pare: nada a fazer.
3. Escreva o artigo seguindo este guia, com `pauta:` igual ao `id` da pauta e `data:` de hoje (horário de Brasília). Pode ajustar o título sugerido.
4. `python3 scripts/validar_artigo.py content/blog/ARQUIVO.md` e corrija até passar.
5. `python3 scripts/build.py` e `python3 -m unittest discover -s tests`. Tudo precisa passar.
6. Commit só do novo arquivo `.md` com a mensagem `blog: TÍTULO` e `git push` na `main`. A Vercel publica sozinha.
7. Se algo falhar e não der para corrigir, não publique: registre o motivo na saída.

## Páginas de curso (desde o redesign)
- Cada curso tem página própria: `/graduacao/<curso>/` e `/pos-graduacao/<curso>/`. Ao citar um curso, linke a página dele e preencha `curso: Nome exato do catálogo` no cabeçalho do artigo: o formulário do artigo já vem com o curso selecionado.
- Só cursos com texto em `data/conteudo-cursos.json` são indexados. Para enriquecer um curso: acrescente chamada, resumo, temas e mercado, sem duração, valores, notas ou grade inventados.
