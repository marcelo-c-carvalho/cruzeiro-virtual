/* Busca de cursos: sugestões com sinônimos e explorador com filtros. Carregado sob demanda. */
(function () {
  "use strict";
  var CV = window.CV, norm = CV.norm;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // termos do dia a dia que levam a áreas, formações ou níveis do catálogo
  var SINONIMOS = [
    [/^(ti|computa|program|informat|software|sistema|dev|app|aplicativ|dados|tecnolog|ciberseg|redes|nuvem|ia$|inteligencia)/, { a: "tecnologia" }],
    [/^(professor|ensin|escola|aula|educa|pedagog|alfabetiz|licenc|crianc|docen)/, { a: "educacao" }],
    [/^(saude|enferm|hospital|clinic|cuidar|cuidado|academia|esporte|nutri|estetic|terapi|farmac|bem-estar)/, { a: "saude" }],
    [/^(empresa|negocio|administr|gestao|gestor|gerent|vendas|vender|comercial|rh$|recursos|financ|contab|contador|empreend|lideranc|marketing)/, { a: "gestao" }],
    [/^(direito|advog|lei$|leis|juridic|policia|seguranca|pericia|investiga|criminal)/, { a: "direito" }],
    [/^(engenh|obra|constru|industri|producao|logistic|mecanic|eletric|automa|calculo|exatas)/, { a: "engenharia" }],
    [/^(design|arte|artes|desenh|fotograf|moda|comunica|jornal|publicid|criacao|video|games|jogos|animacao|musica)/, { a: "comunicacao" }],
    [/^(psicolog|social|sociedade|histori|filosof|sociolog|teolog|human)/, { a: "humanidades" }],
    [/^mba$/, { f: "mba" }],
    [/^(tecnologo|tecnologico)$/, { f: "tecnologo" }],
    [/^bacharel/, { f: "bacharelado" }],
    [/^licencia/, { f: "licenciatura" }],
    [/^especializ/, { f: "especializacao" }],
    [/^(pos|posgraduacao|pos-graduacao)$/, { k: "p" }],
    [/^(graduacao|faculdade|superior)$/, { k: "g" }]
  ];
  var VAZIAS = { de: 1, da: 1, do: 1, das: 1, dos: 1, em: 1, e: 1, a: 1, o: 1, para: 1, com: 1, curso: 1, cursos: 1, quero: 1, fazer: 1, area: 1, na: 1, no: 1 };

  function slugF(f) { return norm(f).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }

  var promessa = null;
  function catalogo() {
    if (!promessa) promessa = fetch("/dados/cursos.json").then(function (r) { return r.json(); }).then(function (d) {
      d.cursos.forEach(function (c) { c._n = norm(c.n); c._f = slugF(c.f); c._palavras = c._n.split(/[^a-z0-9]+/); });
      CV.catalogo = d; return d;
    });
    return promessa;
  }

  function pontuar(c, termos) {
    var total = 0, porNome = true;
    for (var i = 0; i < termos.length; i++) {
      var t = termos[i], p = 0;
      if (c._n.indexOf(t) !== -1) {
        p = 3;
        for (var w = 0; w < c._palavras.length; w++) if (c._palavras[w].indexOf(t) === 0) { p = 5; break; }
      }
      for (var s = 0; s < SINONIMOS.length; s++) {
        if (SINONIMOS[s][0].test(t)) {
          var alvo = SINONIMOS[s][1];
          if (alvo.a && c.a === alvo.a) p = Math.max(p, 2);
          if (alvo.f && c._f === alvo.f) p = Math.max(p, 4);
          if (alvo.k && c.k === alvo.k) p = Math.max(p, 1.5);
        }
      }
      if (!p) return 0; // todos os termos precisam encontrar algo
      if (c._n.indexOf(t) === -1) porNome = false;
      total += p;
    }
    if (c._n.indexOf(termos.join(" ")) === 0) total += 4;
    c._porNome = porNome;
    return total + (c.d ? 0.5 : 0);
  }
  function buscar(cursos, q, filtro) {
    var termos = norm(q).split(/[^a-z0-9-]+/).filter(function (t) { return t && !VAZIAS[t]; });
    var lista = cursos.filter(filtro || function () { return true; });
    if (!termos.length) return lista;
    var r = [];
    lista.forEach(function (c) { var p = pontuar(c, termos); if (p) r.push([p, c]); });
    // se algum curso tem o termo no nome, os sinônimos de área ficam de fora
    if (r.some(function (x) { return x[1]._porNome; })) r = r.filter(function (x) { return x[1]._porNome; });
    r.sort(function (a, b) { return b[0] - a[0] || a[1].n.localeCompare(b[1].n, "pt-BR"); });
    return r.map(function (x) { return x[1]; });
  }
  function rotuloNivel(c) { return c.k === "p" ? (c.f === "MBA" ? "MBA" : "Pós") : c.f; }

  /* ---------- combobox de sugestões ---------- */
  var termosRegistrados = {};
  function registrarBusca(q, n, local) {
    var k = norm(q); if (k.length < 3 || termosRegistrados[k]) return;
    termosRegistrados[k] = 1;
    CV.evento("busca_curso", { termo: k.slice(0, 60), resultados: n, local: local });
  }

  function sugestoes(inp) {
    var lista = document.getElementById(inp.getAttribute("aria-controls"));
    var modo = inp.getAttribute("data-sugestoes");
    var itens = [], ativo = -1, tempo;
    function fechar() { lista.hidden = true; inp.setAttribute("aria-expanded", "false"); inp.removeAttribute("aria-activedescendant"); ativo = -1; }
    function marcar(i) {
      var lis = $$("li[role=option]", lista);
      lis.forEach(function (li, j) { li.setAttribute("aria-selected", j === i ? "true" : "false"); });
      ativo = i;
      if (lis[i]) { inp.setAttribute("aria-activedescendant", lis[i].id); lis[i].scrollIntoView({ block: "nearest" }); }
    }
    function escolher(c) {
      fechar();
      if (modo === "navegar") { registrarBusca(inp.value, itens.length, "sugestao"); location.href = c.u; return; }
      CV.preencherCurso(c.n, c.k === "p" ? "pos" : "graduacao");
      CV.evento("curso_escolhido", { curso: c.n, local: "formulario" });
    }
    function mostrar() {
      var q = inp.value;
      if (norm(q).length < 2) { fechar(); return; }
      catalogo().then(function (d) {
        itens = buscar(d.cursos, q).slice(0, 8);
        lista.innerHTML = "";
        if (!itens.length) {
          var v = document.createElement("li"); v.className = "sug-vazio"; v.textContent = "Nenhum curso com esse nome. Tente outra palavra.";
          lista.appendChild(v);
        }
        itens.forEach(function (c, i) {
          var li = document.createElement("li");
          li.id = inp.id + "-op-" + i; li.setAttribute("role", "option"); li.setAttribute("aria-selected", "false");
          var nome = document.createElement("span"); nome.textContent = c.n;
          var tipo = document.createElement("small"); tipo.textContent = rotuloNivel(c);
          li.appendChild(nome); li.appendChild(tipo);
          li.addEventListener("mousedown", function (e) { e.preventDefault(); escolher(c); });
          lista.appendChild(li);
        });
        lista.hidden = false; inp.setAttribute("aria-expanded", "true"); ativo = -1;
      });
    }
    inp.addEventListener("input", function () { clearTimeout(tempo); tempo = setTimeout(mostrar, 90); });
    inp.addEventListener("keydown", function (e) {
      if (lista.hidden) { if (e.key === "ArrowDown") mostrar(); return; }
      if (e.key === "ArrowDown") { e.preventDefault(); marcar(Math.min(itens.length - 1, ativo + 1)); }
      else if (e.key === "ArrowUp") { e.preventDefault(); marcar(Math.max(0, ativo - 1)); }
      else if (e.key === "Enter" && ativo >= 0) { e.preventDefault(); escolher(itens[ativo]); }
      else if (e.key === "Escape") { fechar(); }
    });
    inp.addEventListener("blur", function () { setTimeout(fechar, 120); });
  }
  $$("[data-sugestoes]").forEach(sugestoes);

  /* ---------- explorador ---------- */
  var exploradores = [];
  function explorador(el) {
    var fonte = el.getAttribute("data-fonte"), nivelFixo = el.getAttribute("data-nivel-fixo");
    var lista = $("[data-resultados]", el), contagem = $("[data-contagem]", el), vazio = $("[data-vazio]", el), mais = $("[data-mais]", el);
    var estado = { q: "", nivel: "", area: "", formacao: "", modalidade: "" };
    var PASSO = matchMedia("(max-width: 759px)").matches ? 8 : 24, limite = PASSO, tempo;
    $$("[data-filtro]", el).forEach(function (f) { estado[f.getAttribute("data-filtro")] = f.value; });
    var q0 = new URLSearchParams(location.search).get("q");
    var campoQ = $("[data-filtro=q]", el);
    if (q0 && campoQ) { campoQ.value = q0.slice(0, 80); estado.q = campoQ.value; }

    function filtro(c) {
      var nivel = estado.nivel || nivelFixo;
      if (nivel === "graduacao" && c.k !== "g") return false;
      if (nivel === "pos" && c.k !== "p") return false;
      if (nivel === "mba" && c.f !== "MBA") return false;
      if (estado.area && c.a !== estado.area) return false;
      if (estado.formacao && c._f !== estado.formacao) return false;
      if (estado.modalidade === "ead" && !c.m) return false;
      if (estado.modalidade === "confirmar" && c.m) return false;
      return true;
    }
    function item(c, areas) {
      var li = document.createElement("li"); li.className = "item-curso";
      var a = document.createElement("a"); a.className = "item-nome"; a.href = c.u; a.textContent = c.n;
      var tags = document.createElement("span"); tags.className = "item-tags";
      [[c.f, ""], [c.m ? "EAD" : "Formato a confirmar", c.m ? "tag-ead" : "tag-confirmar"], [areas[c.a], "tag-area"]].forEach(function (t) {
        var s = document.createElement("span"); s.className = "tag " + t[1]; s.textContent = t[0]; tags.appendChild(s);
      });
      var b = document.createElement("button"); b.type = "button"; b.className = "item-consultar"; b.textContent = "Consultar mensalidade";
      b.setAttribute("data-consultar", c.n); b.setAttribute("data-nivel", c.k === "p" ? "pos" : "graduacao");
      li.appendChild(a); li.appendChild(tags); li.appendChild(b);
      return li;
    }
    function texto(n) { return n === 1 ? "1 curso encontrado" : n + " cursos encontrados"; }

    function aplicarJson(d) {
      var r = buscar(d.cursos, estado.q, filtro);
      if (!estado.q) r.sort(function (a, b) { return (b.d - a.d) || a.n.localeCompare(b.n, "pt-BR"); });
      lista.innerHTML = "";
      var frag = document.createDocumentFragment();
      r.slice(0, limite).forEach(function (c) { frag.appendChild(item(c, d.areas)); });
      lista.appendChild(frag);
      contagem.textContent = texto(r.length);
      vazio.hidden = r.length !== 0;
      mais.hidden = r.length <= limite;
      return r.length;
    }
    function aplicarDom(d) {
      var lis = $$(".item-curso", lista), n = 0;
      var ordem = estado.q ? buscar(d.cursos, estado.q, filtro).map(function (c) { return c.n + "|" + c.f; }) : null;
      var visiveis = ordem ? {} : null;
      if (ordem) ordem.forEach(function (k, i) { visiveis[k] = i + 1; });
      lis.forEach(function (li) {
        var c = { k: li.getAttribute("data-nivel") === "pos" ? "p" : "g", a: li.getAttribute("data-area"), _f: li.getAttribute("data-formacao"),
                  m: li.getAttribute("data-modalidade") === "ead" ? 1 : 0, f: li.querySelector(".tag").textContent };
        var nome = li.querySelector(".item-nome").textContent;
        var ok = filtro(c) && (!visiveis || visiveis[nome + "|" + c.f]);
        li.hidden = !ok; if (ok) n++;
        li._ordem = visiveis ? (visiveis[nome + "|" + c.f] || 1e6) : li._original;
      });
      lis.slice().sort(function (a, b) { return a._ordem - b._ordem; }).forEach(function (li) { lista.appendChild(li); });
      contagem.textContent = texto(n);
      vazio.hidden = n !== 0;
      return n;
    }
    function aplicar(registrar) {
      catalogo().then(function (d) {
        var n = fonte === "json" ? aplicarJson(d) : aplicarDom(d);
        if (registrar && estado.q) registrarBusca(estado.q, n, "explorador");
      });
    }
    el.addEventListener("input", function (e) {
      var f = e.target.getAttribute("data-filtro"); if (!f) return;
      estado[f] = e.target.value; limite = PASSO;
      clearTimeout(tempo); tempo = setTimeout(function () { aplicar(f === "q"); }, f === "q" ? 160 : 0);
    });
    el.addEventListener("change", function (e) {
      var f = e.target.getAttribute("data-filtro"); if (!f || f === "q") return;
      estado[f] = e.target.value; limite = PASSO; aplicar(false);
    });
    $$("[data-nivel-filtro]", el).forEach(function (b, _, todos) {
      b.addEventListener("click", function () {
        todos.forEach(function (o) { o.setAttribute("aria-pressed", "false"); });
        b.setAttribute("aria-pressed", "true"); estado.nivel = b.getAttribute("data-nivel-filtro"); limite = PASSO; aplicar(false);
      });
    });
    mais.addEventListener("click", function () { limite += PASSO; aplicar(false); });
    aplicar(!!q0);
    $$(".item-curso", lista).forEach(function (li, i) { li._original = i; });
    var api = { buscarTermo: function (q) { if (campoQ) campoQ.value = q; estado.q = q; limite = PASSO; aplicar(true); } };
    exploradores.push(api);
    return api;
  }
  $$("[data-explorador]").forEach(explorador);

  /* ---------- busca da abertura ---------- */
  function enviarHero(form) {
    var inp = $("input", form), q = inp.value.trim();
    var exp = document.getElementById("explorar");
    if (!q) { inp.focus(); return; }
    catalogo().then(function (d) {
      var r = buscar(d.cursos, q);
      registrarBusca(q, r.length, "abertura");
      if (r.length === 1) { location.href = r[0].u; return; }
      if (exp && exploradores[0]) {
        exploradores[0].buscarTermo(q);
        exp.scrollIntoView({ behavior: CV.reduzido ? "auto" : "smooth" });
      } else { location.href = "/graduacao/?q=" + encodeURIComponent(q); }
    });
  }
  var hero = $("[data-busca-hero]");
  if (hero) hero.addEventListener("submit", function (e) { e.preventDefault(); enviarHero(hero); });
  CV.busca = { enviarHero: enviarHero, catalogo: catalogo, buscar: buscar };
})();
