(function () {
  "use strict";
  var CFG = window.SITE || {};
  var dataLayer = (window.dataLayer = window.dataLayer || []);
  function evento(nome, dados) { dataLayer.push(Object.assign({ event: nome }, dados || {})); }

  /* ---------- menu ---------- */
  var botaoMenu = document.querySelector(".menu-botao");
  var menu = document.getElementById("menu");
  if (botaoMenu && menu) {
    botaoMenu.addEventListener("click", function () {
      var aberto = menu.classList.toggle("aberto");
      botaoMenu.setAttribute("aria-expanded", String(aberto));
    });
    menu.addEventListener("click", function (e) {
      if (e.target.closest("a")) { menu.classList.remove("aberto"); botaoMenu.setAttribute("aria-expanded", "false"); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.classList.contains("aberto")) {
        menu.classList.remove("aberto"); botaoMenu.setAttribute("aria-expanded", "false"); botaoMenu.focus();
      }
    });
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
  if (CFG.gtm) {
    dataLayer.push({ "gtm.start": Date.now(), event: "gtm.js" });
    var sc = document.createElement("script");
    sc.async = true; sc.src = "https://www.googletagmanager.com/gtm.js?id=" + CFG.gtm;
    document.head.appendChild(sc);
  }
  var aviso = document.getElementById("consentimento");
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

  /* ---------- links de WhatsApp ---------- */
  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[href*='api.whatsapp.com'],a[href*='wa.me']");
    if (a) evento("whatsapp_click", { local: a.getAttribute("data-local") || "" });
  });

  /* ---------- catálogo ---------- */
  document.querySelectorAll("[data-catalogo]").forEach(function (cat) {
    var busca = cat.querySelector("input[type=search]");
    var chips = cat.querySelectorAll(".chip");
    var itens = cat.querySelectorAll(".curso");
    var contagem = cat.querySelector(".contagem");
    var vazio = cat.querySelector(".vazio");
    var area = "todas";
    function norm(t) { return (t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
    function filtrar() {
      var q = norm(busca && busca.value).trim();
      var n = 0;
      itens.forEach(function (li) {
        var ok = (area === "todas" || li.getAttribute("data-area") === area) && (!q || norm(li.getAttribute("data-busca")).indexOf(q) !== -1);
        li.hidden = !ok; if (ok) n++;
      });
      if (contagem) contagem.textContent = n === 1 ? "1 curso encontrado" : n + " cursos encontrados";
      if (vazio) vazio.hidden = n !== 0;
    }
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        chips.forEach(function (o) { o.setAttribute("aria-pressed", "false"); });
        c.setAttribute("aria-pressed", "true"); area = c.getAttribute("data-area"); filtrar();
      });
    });
    if (busca) busca.addEventListener("input", filtrar);
    cat.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-curso]");
      if (!b) return;
      var form = document.getElementById("form-inscricao");
      var campoCurso = form && form.querySelector("[name=curso]");
      if (campoCurso) campoCurso.value = b.getAttribute("data-curso");
      var nivel = form && form.querySelector("[name=nivel][value='" + b.getAttribute("data-nivel") + "']");
      if (nivel) { nivel.checked = true; nivel.dispatchEvent(new Event("change", { bubbles: true })); }
      evento("curso_escolhido", { curso: b.getAttribute("data-curso") });
      var alvo = document.getElementById("inscricao");
      if (alvo) { alvo.scrollIntoView(); var p = form.querySelector("[name=nome]"); if (p) p.focus({ preventScroll: true }); }
    });
    filtrar();
  });

  /* ---------- formulário ---------- */
  var form = document.getElementById("form-inscricao");
  if (!form) return;
  var status = form.querySelector(".status");
  var depois = form.querySelector(".depois-envio");
  var botao = form.querySelector("button[type=submit]");
  var listaGrad = document.getElementById("cursos-graduacao");
  var listaPos = document.getElementById("cursos-pos");
  var campoCurso = form.querySelector("[name=curso]");
  var blocoMomento = form.querySelector("[data-so-graduacao]");

  function nivelAtual() { var n = form.querySelector("[name=nivel]:checked"); return n ? n.value : ""; }
  function ajustarNivel() {
    var n = nivelAtual();
    if (campoCurso) campoCurso.setAttribute("list", n === "pos" ? "cursos-pos" : n === "graduacao" ? "cursos-graduacao" : "cursos-todos");
    if (blocoMomento) blocoMomento.hidden = n === "pos";
  }
  form.addEventListener("change", function (e) { if (e.target.name === "nivel") ajustarNivel(); });
  ajustarNivel();
  var iniciou = false;
  form.addEventListener("input", function () { if (!iniciou) { iniciou = true; evento("form_iniciado"); } });

  var params = new URLSearchParams(location.search);
  var utm = {};
  ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "gclid", "fbclid"].forEach(function (k) {
    var v = params.get(k); if (v) utm[k] = v.slice(0, 120);
  });
  try {
    if (Object.keys(utm).length) sessionStorage.setItem("utm", JSON.stringify(utm));
    else utm = JSON.parse(sessionStorage.getItem("utm") || "{}");
  } catch (e) {}

  function erro(campo, msg) {
    var el = form.querySelector("[name=" + campo + "]");
    var box = form.querySelector("[data-erro=" + campo + "]");
    if (el) el.setAttribute("aria-invalid", msg ? "true" : "false");
    if (box) box.textContent = msg || "";
    return !msg;
  }
  function validar(d) {
    var ok = true;
    ok = erro("nome", d.nome.trim().length < 2 ? "Conte como podemos chamar você." : "") && ok;
    ok = erro("email", /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(d.email.trim()) ? "" : "Confira o e-mail: ele é usado para enviar as informações do curso.") && ok;
    var dig = d.whatsapp.replace(/\D/g, "");
    ok = erro("whatsapp", dig.length >= 10 && dig.length <= 13 ? "" : "Informe o WhatsApp com DDD, por exemplo (19) 99999-9999.") && ok;
    ok = erro("nivel", d.nivel ? "" : "Escolha graduação, pós ou ainda não sei.") && ok;
    ok = erro("aceite", d.aceite ? "" : "Para entrarmos em contato, precisamos da sua autorização.") && ok;
    return ok;
  }
  function mensagemWhats(d) {
    var nivel = d.nivel === "pos" ? "pós-graduação" : d.nivel === "graduacao" ? "graduação" : "graduação ou pós";
    var t = "Olá! Sou " + d.nome.trim().split(" ")[0] + " e acabei de me cadastrar no site. Quero saber mais sobre " + nivel + (d.curso ? " em " + d.curso : "") + ".";
    return "https://api.whatsapp.com/send?phone=" + CFG.whatsapp + "&text=" + encodeURIComponent(t);
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var fd = new FormData(form);
    var d = {
      nome: String(fd.get("nome") || ""), email: String(fd.get("email") || ""), whatsapp: String(fd.get("whatsapp") || ""),
      cidade: String(fd.get("cidade") || ""), nivel: String(fd.get("nivel") || ""), curso: String(fd.get("curso") || ""),
      momento: String(fd.get("momento") || ""), aceite: fd.get("aceite") === "sim", site: String(fd.get("site") || ""),
      pagina: location.pathname, utm: utm
    };
    status.className = "status"; status.textContent = "";
    if (!validar(d)) {
      var primeiro = form.querySelector("[aria-invalid=true]"); if (primeiro) primeiro.focus();
      status.className = "status erro"; status.textContent = "Revise os campos destacados.";
      return;
    }
    botao.disabled = true; var rotulo = botao.innerHTML; botao.textContent = "Enviando seu cadastro…";
    status.textContent = "Enviando. Aguarde um instante.";
    var link = depois && depois.querySelector("a");
    if (link) link.href = mensagemWhats(d);
    var ctrl = "AbortController" in window ? new AbortController() : null;
    var tempo = setTimeout(function () { if (ctrl) ctrl.abort(); }, 20000);
    fetch("/api/lead", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d), signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok || !res.j.ok) throw new Error(res.j && res.j.erro || "falha");
        status.className = "status ok";
        status.textContent = "Recebemos seu cadastro, " + d.nome.trim().split(" ")[0] + "! Nossa equipe vai entrar em contato pelo WhatsApp. Se preferir, fale com a gente agora.";
        if (depois) depois.hidden = false;
        evento("lead_enviado", { nivel: d.nivel, curso: d.curso });
        form.querySelectorAll("input:not([type=radio]):not([type=checkbox]):not([name=site])").forEach(function (i) { i.value = ""; });
      })
      .catch(function () {
        status.className = "status erro";
        status.textContent = "Não conseguimos confirmar seu cadastro. Tente de novo em instantes ou fale com a equipe pelo WhatsApp.";
        if (depois) depois.hidden = false;
        evento("lead_falhou");
      })
      .finally(function () { clearTimeout(tempo); botao.disabled = false; botao.innerHTML = rotulo; });
  });
})();
