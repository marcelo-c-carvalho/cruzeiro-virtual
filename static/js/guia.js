/* Guia de cursos: cinco perguntas, áreas em destaque e cursos do catálogo. Não é teste vocacional. */
(function () {
  "use strict";
  var CV = window.CV;
  var dadosEl = document.getElementById("guia-dados");
  if (!dadosEl) return;
  var D = JSON.parse(dadosEl.textContent);

  function el(tag, attrs, texto) {
    var n = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (texto != null) n.textContent = texto;
    return n;
  }
  function catalogo() {
    if (CV.busca) return CV.busca.catalogo();
    return CV.carregar("busca").then(function () { return CV.busca.catalogo(); });
  }

  function iniciar(raiz) {
    var palco = raiz.querySelector("[data-guia-palco]"), inicio = raiz.querySelector("[data-guia-inicio]");
    var respostas = [];
    inicio.hidden = true; palco.hidden = false;
    CV.evento("quiz_iniciado", { pagina: location.pathname });

    function pergunta(i) {
      var q = D.perguntas[i];
      palco.innerHTML = "";
      var box = el("div", { class: "guia-etapa" });
      var prog = el("div", { class: "guia-progresso", "aria-hidden": "true" }); var barra = el("span"); barra.style.width = ((i) / D.perguntas.length * 100) + "%"; prog.appendChild(barra);
      box.appendChild(prog);
      box.appendChild(el("p", { class: "guia-contador" }, "Pergunta " + (i + 1) + " de " + D.perguntas.length));
      var h = el("h3", { class: "guia-pergunta", tabindex: "-1" }, q.pergunta); box.appendChild(h);
      var ul = el("ul", { class: "guia-opcoes" });
      q.opcoes.forEach(function (op, j) {
        var li = el("li"), b = el("button", { type: "button" }, op.texto);
        b.addEventListener("click", function () { respostas[i] = j; if (i + 1 < D.perguntas.length) pergunta(i + 1); else resultado(); });
        li.appendChild(b); ul.appendChild(li);
      });
      box.appendChild(ul);
      if (i > 0) { var v = el("button", { type: "button", class: "guia-voltar" }, "Voltar"); v.addEventListener("click", function () { pergunta(i - 1); }); box.appendChild(v); }
      palco.appendChild(box);
      requestAnimationFrame(function () { barra.style.width = ((i + 1) / D.perguntas.length * 100) + "%"; });
      h.focus({ preventScroll: true });
    }

    function resultado() {
      var pontos = {}, objetivo = "", nivel = "graduacao";
      respostas.forEach(function (j, i) {
        var op = D.perguntas[i].opcoes[j];
        Object.keys(op.pesos || {}).forEach(function (a) { pontos[a] = (pontos[a] || 0) + op.pesos[a]; });
        if (op.objetivo) objetivo = op.objetivo;
        if (op.nivel) nivel = op.nivel;
      });
      var areas = Object.keys(D.areas).sort(function (a, b) { return (pontos[b] || 0) - (pontos[a] || 0); }).slice(0, 2);
      var k = nivel === "pos" ? "p" : "g";
      catalogo().then(function (cat) {
        function escolher(area, n) {
          var l = cat.cursos.filter(function (c) { return c.a === area && c.k === k; });
          l.sort(function (a, b) {
            var ea = objetivo === "ensinar" && /Licenciatura|Docência/.test(a.f + a.n) ? 1 : 0, eb = objetivo === "ensinar" && /Licenciatura|Docência/.test(b.f + b.n) ? 1 : 0;
            var ma = objetivo === "crescer" && a.f === "MBA" ? 1 : 0, mb = objetivo === "crescer" && b.f === "MBA" ? 1 : 0;
            return (eb - ea) || (mb - ma) || (b.d - a.d) || a.n.localeCompare(b.n, "pt-BR");
          });
          return l.slice(0, n);
        }
        var cursos = escolher(areas[0], 4).concat(escolher(areas[1], 3));
        if (cursos.length < 4) cursos = cursos.concat(escolher("gestao", 4 - cursos.length));
        mostrar(areas, nivel, cursos);
        CV.evento("quiz_concluido", { areas: areas.join(","), nivel: nivel, pagina: location.pathname });
      });
    }

    function mostrar(areas, nivel, cursos) {
      palco.innerHTML = "";
      var box = el("div", { class: "guia-etapa guia-resultado" });
      var h = el("h3", { tabindex: "-1" }, "Áreas que combinam com as suas respostas");
      box.appendChild(h);
      var tags = el("p", { class: "guia-areas" });
      areas.forEach(function (a) { tags.appendChild(el("span", null, D.areas[a].nome)); });
      box.appendChild(tags);
      box.appendChild(el("p", null, D.areas[areas[0]].resumo));
      var intro = nivel === "pos" ? "Como você já tem graduação, separamos pós-graduações e MBAs. Uma segunda graduação também é possível."
        : nivel === "transferencia" ? "Na transferência, o seu histórico é analisado para aproveitar disciplinas. Alguns cursos de graduação nessas áreas:"
        : "Alguns cursos de graduação nessas áreas:";
      box.appendChild(el("p", { class: "nota" }, intro));
      var ul = el("ul", { class: "guia-cursos" });
      cursos.forEach(function (c) {
        var li = el("li"), a = el("a", { href: c.u }, c.n), s = el("span", null, c.f);
        var b = el("button", { type: "button", class: "item-consultar", "data-consultar": c.n, "data-nivel": c.k === "p" ? "pos" : "graduacao" }, "Consultar");
        var esq = el("div"); esq.appendChild(a); esq.appendChild(el("br")); esq.appendChild(s);
        li.appendChild(esq); li.appendChild(b); ul.appendChild(li);
      });
      box.appendChild(ul);
      var acoes = el("div", { class: "guia-acoes" });
      var nomes = areas.map(function (a) { return D.areas[a].nome.toLowerCase(); }).join(" e ");
      var w = el("a", { class: "btn btn-whats", target: "_blank", rel: "noopener", "data-local": "guia-resultado",
        href: CV.whatsUrl("Olá! Fiz o guia de cursos no site e as áreas sugeridas foram " + nomes + ". Gostaria de conversar com um consultor sobre os cursos e as mensalidades.") }, "Conversar com um consultor");
      var r = el("button", { type: "button", class: "btn btn-linha" }, "Refazer o guia");
      r.addEventListener("click", function () { respostas = []; pergunta(0); });
      acoes.appendChild(w); acoes.appendChild(r);
      box.appendChild(acoes);
      box.appendChild(el("p", { class: "nota" }, "Este guia aponta interesses a partir das suas respostas. Não é um teste vocacional nem psicológico."));
      palco.appendChild(box);
      h.focus({ preventScroll: true });
      if (palco.getBoundingClientRect().top < 0) palco.scrollIntoView({ behavior: CV.reduzido ? "auto" : "smooth", block: "start" });
    }
    pergunta(0);
  }
  CV.guia = { iniciar: iniciar };
})();
