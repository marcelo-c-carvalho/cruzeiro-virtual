/* Núcleo do site. Módulos pesados (busca, guia, céu animado) são carregados sob demanda. */
(function () {
  "use strict";
  var CFG = window.SITE || {};
  var dataLayer = (window.dataLayer = window.dataLayer || []);
  var reduzido = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ---------- eventos (sem dados pessoais) ---------- */
  var enviados = {};
  function evento(nome, dados, chaveUnica) {
    if (chaveUnica) { if (enviados[chaveUnica]) return; enviados[chaveUnica] = 1; }
    dataLayer.push(Object.assign({ event: nome }, dados || {}));
  }

  /* ---------- utilidades compartilhadas com os módulos ---------- */
  function norm(t) { return (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim(); }
  function msgCurso(c) { return "Olá! Tenho interesse no curso de " + c + " e gostaria de receber informações sobre mensalidades, formas de ingresso e condições para " + CFG.ano + "."; }
  function whatsUrl(t) { return "https://api.whatsapp.com/send?phone=" + CFG.whatsapp + "&text=" + encodeURIComponent(t); }
  var modulos = {};
  function carregar(nome) {
    if (!modulos[nome]) {
      modulos[nome] = new Promise(function (ok, falha) {
        var s = document.createElement("script");
        s.src = "/js/" + nome + ".js?v=" + CFG.v; s.async = true;
        s.onload = ok; s.onerror = falha;
        document.head.appendChild(s);
      });
    }
    return modulos[nome];
  }
  var CV = (window.CV = { evento: evento, norm: norm, msgCurso: msgCurso, whatsUrl: whatsUrl, carregar: carregar, reduzido: reduzido });

  // Estrela animada da abertura: toca só quando visível e quando o movimento não foi reduzido.
  var videoEstrela = document.querySelector("[data-video-movimento]");
  if (videoEstrela && !reduzido) {
    var tocar = function (sim) { if (sim) { var p = videoEstrela.play(); if (p && p.catch) p.catch(function () {}); } else videoEstrela.pause(); };
    if ("IntersectionObserver" in window) new IntersectionObserver(function (es) { tocar(es[0].isIntersecting); }).observe(videoEstrela);
    else tocar(true);
  }

  /* ---------- menu ---------- */
  var botaoMenu = $(".menu-botao"), menu = $("#menu");
  function fecharMenu(foco) {
    menu.classList.remove("aberto"); botaoMenu.setAttribute("aria-expanded", "false");
    if (foco) botaoMenu.focus();
  }
  if (botaoMenu && menu) {
    botaoMenu.addEventListener("click", function () {
      var aberto = menu.classList.toggle("aberto");
      botaoMenu.setAttribute("aria-expanded", String(aberto));
      if (aberto) { var a = $("a", menu); if (a) a.focus(); }
    });
    menu.addEventListener("click", function (e) { if (e.target.closest("a")) fecharMenu(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && menu.classList.contains("aberto")) fecharMenu(true); });
  }

  /* ---------- consentimento e GTM ---------- */
  function gtag() { dataLayer.push(arguments); }
  gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied", wait_for_update: 500 });
  var escolha = null;
  try { escolha = localStorage.getItem("consentimento"); } catch (e) {}
  function aplicar(valor) {
    var s = valor === "aceito" ? "granted" : "denied";
    gtag("consent", "update", { ad_storage: s, ad_user_data: s, ad_personalization: s, analytics_storage: s });
  }
  if (escolha) aplicar(escolha);
  function iniciarGTM() {
    if (!CFG.gtm || window.__gtm) return; window.__gtm = 1;
    dataLayer.push({ "gtm.start": Date.now(), event: "gtm.js" });
    var sc = document.createElement("script");
    sc.async = true; sc.src = "https://www.googletagmanager.com/gtm.js?id=" + CFG.gtm;
    document.head.appendChild(sc);
  }
  // GTM entra depois do carregamento para não competir com o conteúdo principal
  if (document.readyState === "complete") setTimeout(iniciarGTM, 1200);
  else addEventListener("load", function () { setTimeout(iniciarGTM, 1200); });
  ["pointerdown", "keydown", "scroll"].forEach(function (t) { addEventListener(t, iniciarGTM, { once: true, passive: true }); });
  var aviso = $("#consentimento");
  if (aviso && !escolha) {
    aviso.hidden = false;
    aviso.addEventListener("click", function (e) {
      var b = e.target.closest("[data-consentimento]");
      if (!b) return;
      var v = b.getAttribute("data-consentimento");
      try { localStorage.setItem("consentimento", v); } catch (err) {}
      aplicar(v); aviso.hidden = true;
    });
  }

  /* ---------- origem do visitante ---------- */
  var params = new URLSearchParams(location.search);
  var utm = {};
  ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "gclid", "fbclid"].forEach(function (k) {
    var v = params.get(k); if (v) utm[k] = v.slice(0, 120);
  });
  var entrada = location.pathname;
  try {
    if (Object.keys(utm).length) sessionStorage.setItem("utm", JSON.stringify(utm));
    else utm = JSON.parse(sessionStorage.getItem("utm") || "{}");
    if (sessionStorage.getItem("entrada")) entrada = sessionStorage.getItem("entrada");
    else sessionStorage.setItem("entrada", entrada);
  } catch (e) {}

  /* ---------- cliques rastreados ---------- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[href*='api.whatsapp.com'],a[href*='wa.me']");
    if (a) evento("whatsapp_click", { local: a.getAttribute("data-local") || "", pagina: location.pathname });
    var c = e.target.closest("[data-consulta]");
    if (c) evento("consulta_mensalidade", { local: c.getAttribute("data-consulta"), pagina: location.pathname });
    var b = e.target.closest("[data-consultar]");
    if (b) {
      e.preventDefault();
      preencherCurso(b.getAttribute("data-consultar"), b.getAttribute("data-nivel"));
      evento("consulta_mensalidade", { local: "botao-curso", curso: b.getAttribute("data-consultar") });
      var alvo = $("#consultar");
      if (alvo) {
        alvo.scrollIntoView({ behavior: reduzido ? "auto" : "smooth", block: "start" });
        var n = $("#f-nome"); if (n) setTimeout(function () { n.focus({ preventScroll: true }); }, reduzido ? 0 : 450);
      }
    }
  });

  /* ---------- página de curso ---------- */
  var visto = $("[data-curso-visto]");
  if (visto) evento("curso_visualizado", { curso: visto.getAttribute("data-curso-visto"), nivel: visto.getAttribute("data-nivel") }, "curso");

  /* ---------- palavras da abertura ---------- */
  var rot = $(".rotativo");
  if (rot && !reduzido) {
    var palavras = $$("span", rot), i = 0;
    setInterval(function () {
      if (document.hidden) return;
      var atual = palavras[i]; i = (i + 1) % palavras.length;
      atual.classList.remove("atual"); atual.classList.add("saindo");
      palavras[i].classList.remove("saindo"); palavras[i].classList.add("atual");
      setTimeout(function () { atual.classList.remove("saindo"); }, 520);
    }, 2600);
  }

  /* ---------- observadores: revelação, contadores, módulos ---------- */
  var io = "IntersectionObserver" in window;
  function quandoVisivel(el, fn, margem) {
    if (!io) return fn();
    var o = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { o.disconnect(); fn(); } });
    }, { rootMargin: margem || "0px 0px -10% 0px" });
    o.observe(el);
  }
  $$(".proximo-foto,.revela").forEach(function (el) { quandoVisivel(el, function () { el.classList.add("visivel"); }); });
  $$("[data-contador]").forEach(function (el) {
    if (reduzido) return;
    var fim = parseInt(el.getAttribute("data-contador"), 10);
    quandoVisivel(el, function () {
      var t0 = performance.now(), dur = 1300;
      (function passo(t) {
        var p = Math.min(1, (t - t0) / dur), ease = 1 - Math.pow(1 - p, 3);
        el.textContent = String(Math.round(fim * ease));
        if (p < 1) requestAnimationFrame(passo);
      })(t0);
    });
  });

  /* linhas que acompanham a rolagem (sem prender a rolagem) */
  var trajetos = $$("[data-vias],[data-trajetoria]");
  if (trajetos.length && !reduzido) {
    var pendente = false;
    function atualizar() {
      pendente = false;
      var h = innerHeight;
      trajetos.forEach(function (el) {
        var r = el.getBoundingClientRect();
        var p = (h * 0.85 - r.top) / (r.height * 0.9 + h * 0.25);
        el.style.setProperty("--p", Math.max(0, Math.min(1, p)).toFixed(3));
      });
    }
    addEventListener("scroll", function () { if (!pendente) { pendente = true; requestAnimationFrame(atualizar); } }, { passive: true });
    addEventListener("resize", atualizar);
    atualizar();
  }

  /* busca e explorador */
  var temBusca = $("[data-sugestoes],[data-explorador]");
  if (temBusca) {
    var exp = $("[data-explorador]");
    if (exp) quandoVisivel(exp, function () { carregar("busca"); }, "600px 0px");
    $$("[data-sugestoes]").forEach(function (inp) {
      inp.addEventListener("focus", function () { carregar("busca"); }, { once: true });
    });
    var hero = $("[data-busca-hero]");
    if (hero) hero.addEventListener("submit", function (e) {
      if (!window.CV.busca) { e.preventDefault(); carregar("busca").then(function () { window.CV.busca.enviarHero(hero); }); }
    });
  }
  /* guia de cursos */
  var guia = $("[data-guia]");
  if (guia) {
    quandoVisivel(guia, function () { carregar("guia"); }, "400px 0px");
    var comecar = $("[data-guia-comecar]", guia);
    comecar.addEventListener("click", function () {
      carregar("guia").then(function () { window.CV.guia.iniciar(guia); });
    });
  }
  /* céu animado da abertura */
  var ceu = $("[data-ceu]");
  var economia = navigator.connection && (navigator.connection.saveData || /2g/.test(navigator.connection.effectiveType || ""));
  if (ceu && !reduzido && !economia) {
    var iniciarCeu = function () { carregar("ceu"); };
    if (document.readyState === "complete") setTimeout(iniciarCeu, 300);
    else addEventListener("load", function () { setTimeout(iniciarCeu, 300); });
  }

  /* ---------- carrossel ---------- */
  $$("[data-carrossel]").forEach(function (car) {
    var trilho = $(".trilho", car), ant = $("[data-anterior]", car), prox = $("[data-proximo]", car), barra = $("[data-progresso]", car);
    function passo() { var c = trilho.firstElementChild; return c ? c.getBoundingClientRect().width + 20 : 300; }
    function estado() {
      var max = trilho.scrollWidth - trilho.clientWidth;
      ant.disabled = trilho.scrollLeft <= 4;
      prox.disabled = trilho.scrollLeft >= max - 4;
      var visivel = trilho.clientWidth / trilho.scrollWidth;
      var p = max > 0 ? visivel + (1 - visivel) * (trilho.scrollLeft / max) : 1;
      barra.parentNode.style.setProperty("--p", p.toFixed(3));
      barra.style.setProperty("--p", p.toFixed(3));
    }
    ant.addEventListener("click", function () { trilho.scrollBy({ left: -passo(), behavior: reduzido ? "auto" : "smooth" }); });
    prox.addEventListener("click", function () { trilho.scrollBy({ left: passo(), behavior: reduzido ? "auto" : "smooth" }); });
    trilho.addEventListener("keydown", function (e) {
      if (e.target !== trilho) return;
      if (e.key === "ArrowRight") { e.preventDefault(); prox.click(); }
      if (e.key === "ArrowLeft") { e.preventDefault(); ant.click(); }
    });
    trilho.addEventListener("scroll", function () { requestAnimationFrame(estado); }, { passive: true });
    addEventListener("resize", estado);
    estado();
  });

  /* ---------- barra móvel e botão flutuante ---------- */
  var barraMovel = $("[data-barra]"), flutuante = $(".whats-flutuante");
  var painel = $("#consultar"), rodape = $(".rodape");
  var cobertos = {};
  function ajustarFixos() {
    var ocultar = cobertos.form || cobertos.rodape || cobertos.teclado;
    if (barraMovel) barraMovel.classList.toggle("oculta", !!ocultar);
    if (flutuante) flutuante.classList.toggle("oculta", !!(cobertos.form || cobertos.rodape));
  }
  if (io) {
    var obs = new IntersectionObserver(function (es) {
      es.forEach(function (en) { cobertos[en.target === painel ? "form" : "rodape"] = en.isIntersecting; });
      ajustarFixos();
    }, { threshold: 0.05 });
    if (painel) obs.observe(painel);
    if (rodape) obs.observe(rodape);
  }
  document.addEventListener("focusin", function (e) { if (e.target.matches("input,select,textarea")) { cobertos.teclado = true; ajustarFixos(); } });
  document.addEventListener("focusout", function () { cobertos.teclado = false; setTimeout(ajustarFixos, 50); });

  /* ---------- formulário em duas etapas ---------- */
  // Filtro da página de cursos de curta duração
  var filtroCC = $("[data-cc-filtro]");
  if (filtroCC) {
    var itensCC = [].slice.call(document.querySelectorAll("[data-cc-bloco] li[data-n]"));
    itensCC.forEach(function (li) { li._n = norm(li.getAttribute("data-n")); });
    var vazioCC = $("[data-cc-vazio]"), esperaCC;
    filtroCC.addEventListener("input", function () {
      clearTimeout(esperaCC);
      esperaCC = setTimeout(function () {
        var q = norm(filtroCC.value), total = 0;
        itensCC.forEach(function (li) { var ok = !q || li._n.indexOf(q) > -1; li.hidden = !ok; if (ok) total++; });
        [].forEach.call(document.querySelectorAll("[data-cc-grupo]"), function (g) {
          var vis = g.querySelector("li[data-n]:not([hidden])");
          g.hidden = !vis;
          if (g.tagName === "DETAILS") g.open = !!q && !!vis;
        });
        [].forEach.call(document.querySelectorAll("[data-cc-bloco]"), function (b) { b.hidden = !b.querySelector("[data-cc-grupo]:not([hidden])"); });
        vazioCC.hidden = total > 0;
      }, 120);
    });
  }

  var form = $("#form-lead");
  function preencherCurso(nome, nivel) {
    if (!form) return;
    var campo = form.querySelector("[name=curso]"), ind = form.querySelector("[name=indeciso]");
    if (campo) { campo.value = nome || ""; campo.disabled = false; }
    if (ind) ind.checked = false;
    if (nivel) form.querySelector("[name=nivel]").value = nivel;
    erro("curso", "");
  }
  CV.preencherCurso = preencherCurso;
  function erro(campo, msg) {
    if (!form) return !msg;
    var el = form.querySelector("[name=" + campo + "]");
    var box = form.querySelector("[data-erro=" + campo + "]");
    if (el) { el.setAttribute("aria-invalid", msg ? "true" : "false"); if (box) { if (!box.id) box.id = "erro-" + campo; if (msg) el.setAttribute("aria-describedby", box.id); else el.removeAttribute("aria-describedby"); } }
    if (box) box.textContent = msg || "";
    return !msg;
  }
  if (!form) return;
  var etapa1 = $("[data-etapa='1']", form), etapa2 = $("[data-etapa='2']", form);
  var status = $(".status", etapa1), botao = $("button[type=submit]", form);
  var campoCurso = form.querySelector("[name=curso]"), indeciso = form.querySelector("[name=indeciso]");
  var enviado = null;

  indeciso.addEventListener("change", function () {
    campoCurso.disabled = indeciso.checked;
    if (indeciso.checked) campoCurso.value = "";
    erro("curso", "");
  });
  form.addEventListener("input", function () { evento("form_iniciado", { pagina: location.pathname }, "form"); });

  function dados() {
    var fd = new FormData(form);
    return {
      nome: String(fd.get("nome") || "").trim(), whatsapp: String(fd.get("whatsapp") || ""), email: String(fd.get("email") || "").trim().toLowerCase(),
      curso: indeciso.checked ? "" : String(campoCurso.value || "").trim(), indeciso: indeciso.checked,
      nivel: String(fd.get("nivel") || ""), aceite: fd.get("aceite") === "sim", site: String(fd.get("site") || ""),
      pagina: location.pathname, entrada: entrada, intencao: form.getAttribute("data-intencao") || "", utm: utm
    };
  }
  function validar(d) {
    var ok = true;
    ok = erro("nome", d.nome.length < 2 ? "Conte como podemos chamar você." : "") && ok;
    var dig = d.whatsapp.replace(/\D/g, "");
    ok = erro("whatsapp", dig.length >= 10 && dig.length <= 13 ? "" : "Informe o WhatsApp com DDD, por exemplo (11) 99999-9999.") && ok;
    ok = erro("email", /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email) ? "" : "Informe um e-mail válido, por exemplo voce@email.com.") && ok;
    ok = erro("curso", d.curso || d.indeciso ? "" : "Escolha um curso ou marque “Ainda não decidi”.") && ok;
    ok = erro("aceite", d.aceite ? "" : "Para a equipe entrar em contato, precisamos da sua autorização.") && ok;
    return ok;
  }
  function definirNivel(d) {
    if (d.indeciso) return "indeciso";
    var cat = CV.catalogo && CV.catalogo.cursos;
    if (cat && d.curso) {
      var alvo = norm(d.curso);
      for (var i = 0; i < cat.length; i++) if (norm(cat[i].n) === alvo) return cat[i].k === "p" ? "pos" : "graduacao";
    }
    return d.nivel || "indeciso";
  }
  function mensagemPos(d) {
    var nome = d.nome.split(" ")[0];
    var base = d.curso ? "Tenho interesse no curso de " + d.curso + " e gostaria de receber informações sobre mensalidades, formas de ingresso e condições para " + CFG.ano + "."
      : "Ainda não decidi o curso e gostaria de uma orientação, com mensalidades e formas de ingresso para " + CFG.ano + ".";
    return "Olá! Sou " + nome + " e acabei de pedir a consulta no site. " + base;
  }
  function postar(corpo) {
    var ctrl = "AbortController" in window ? new AbortController() : null;
    var tempo = setTimeout(function () { if (ctrl) ctrl.abort(); }, 20000);
    return fetch("/api/lead", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo), signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !j.ok) throw new Error("falha"); return j; }); })
      .finally(function () { clearTimeout(tempo); });
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var d = dados();
    status.className = "status"; status.textContent = "";
    if (!validar(d)) {
      var primeiro = form.querySelector("[aria-invalid=true]"); if (primeiro) primeiro.focus();
      return;
    }
    d.nivel = definirNivel(d);
    d.etapa = "inicial";
    evento("formulario_enviado", { nivel: d.nivel, intencao: d.intencao, pagina: location.pathname });
    botao.disabled = true; var rotulo = botao.innerHTML; botao.textContent = "Enviando…";
    postar(d).then(function () {
      enviado = d;
      evento("lead_enviado", { nivel: d.nivel, curso: d.curso || "indeciso", intencao: d.intencao, pagina: location.pathname }, "lead");
      var link = $("[data-whats-pos]", form); link.href = whatsUrl(mensagemPos(d));
      etapa1.hidden = true; etapa2.hidden = false;
      var conf = $(".confirmado", etapa2);
      var painel = form.closest(".form-painel") || form;
      painel.scrollIntoView({ behavior: reduzido ? "auto" : "smooth", block: "start" });
      conf.focus({ preventScroll: true });
    }).catch(function () {
      status.className = "status erro";
      status.innerHTML = "";
      status.appendChild(document.createTextNode("Não conseguimos confirmar o envio. Tente de novo em instantes ou "));
      var a = document.createElement("a"); a.href = whatsUrl(mensagemPos(d)); a.target = "_blank"; a.rel = "noopener"; a.setAttribute("data-local", "falha-envio");
      a.textContent = "fale com a equipe pelo WhatsApp"; status.appendChild(a); status.appendChild(document.createTextNode("."));
      evento("lead_falhou", { pagina: location.pathname });
    }).finally(function () { botao.disabled = false; botao.innerHTML = rotulo; });
  });

  var botaoComp = $("[data-enviar-complemento]", form), statusComp = $("[data-status-complemento]", form);
  botaoComp.addEventListener("click", function () {
    if (!enviado) return;
    var cidade = form.querySelector("[name=cidade]").value.trim();
    var momento = form.querySelector("[name=momento]").value;
    statusComp.className = "status"; statusComp.textContent = "";
    if (!cidade && !momento) { statusComp.className = "status erro"; statusComp.textContent = "Preencha pelo menos um campo, ou siga pelo WhatsApp."; return; }
    botaoComp.disabled = true;
    postar(Object.assign({}, enviado, { etapa: "complemento", cidade: cidade, momento: momento })).then(function () {
      statusComp.className = "status ok"; statusComp.textContent = "Pronto, informações recebidas.";
      evento("lead_complemento", {}, "complemento");
      botaoComp.hidden = true;
    }).catch(function () {
      statusComp.className = "status erro"; statusComp.textContent = "Não conseguimos enviar agora. Você pode mandar essas informações no WhatsApp.";
      botaoComp.disabled = false;
    });
  });
})();
