# Direção visual: constelação de carreiras

A estrela da marca (contorno de cinco pontas com a órbita azul do logo) é o ponto de partida. Cursos e caminhos viram pontos ligados por trajetórias.

| Decisão | Aplicação |
|---|---|
| Cores: abismo `#00213f`, marca `#003b71`, céu `#009cde`, brilho `#5fd0f7`, névoa `#eef4f9`, sol `#f5d547` (só pontos de destaque) | Abertura, campanha, consulta e rodapé no azul profundo; catálogo, ingresso e dúvidas em névoa; texto `#0b2540` / `#3d5a75` (contraste ≥ 7:1 no branco) |
| Tipografia: Bricolage Grotesque (títulos, 600–800) e Figtree (texto) | Títulos grandes e compactos; corpo com 17px e linhas de até ~70 caracteres |
| Estrela + órbita desenhadas em SVG | Abertura (traço que se desenha), campanha, ritmo (órbita), arte de cursos e posts |
| Arte gerada por código (`arte()` em `scripts/build.py`) | Cada curso e artigo tem uma constelação própria, determinística, sem foto de banco de imagens |
| Movimento | Um momento orquestrado na abertura (entrada + céu em Canvas + palavras); trajetórias que acompanham a rolagem nas jornadas e nas formas de ingresso; microinterações nos botões. Sem scroll-jacking. `prefers-reduced-motion` desliga tudo que não é essencial |
| Celular | Foto no topo com máscara, formulário antes dos argumentos, barra fixa “Consultar valores / WhatsApp” que some quando o formulário, o rodapé ou o teclado aparecem |
