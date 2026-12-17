/* Céu da abertura: pontos que se ligam como constelações. Pausa fora da tela. */
(function () {
  "use strict";
  var canvas = document.querySelector("[data-ceu]");
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext("2d");
  var secao = canvas.parentNode;
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = 0, H = 0, pontos = [], ativo = true, mouse = { x: -999, y: -999 }, quadro;
  var DIST = 120;

  function medir() {
    var r = secao.getBoundingClientRect();
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.round(Math.min(110, Math.max(36, W * H / 14000)));
    pontos = [];
    for (var i = 0; i < n; i++) {
      pontos.push({ x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .16, vy: (Math.random() - .5) * .12,
                    r: Math.random() * 1.4 + .4, f: Math.random() * Math.PI * 2 });
    }
  }
  function desenhar(t) {
    ctx.clearRect(0, 0, W, H);
    for (var i = 0; i < pontos.length; i++) {
      var p = pontos[i];
      p.x += p.vx; p.y += p.vy;
      if (p.x < -10) p.x = W + 10; if (p.x > W + 10) p.x = -10;
      if (p.y < -10) p.y = H + 10; if (p.y > H + 10) p.y = -10;
    }
    ctx.lineWidth = 1;
    for (i = 0; i < pontos.length; i++) {
      var a = pontos[i];
      for (var j = i + 1; j < pontos.length; j++) {
        var b = pontos[j], dx = a.x - b.x, dy = a.y - b.y, d = dx * dx + dy * dy;
        if (d < DIST * DIST) {
          var al = (1 - Math.sqrt(d) / DIST) * .32;
          ctx.strokeStyle = "rgba(127,211,245," + al.toFixed(3) + ")";
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
        }
      }
      var mx = a.x - mouse.x, my = a.y - mouse.y, md = mx * mx + my * my;
      if (md < 180 * 180) {
        ctx.strokeStyle = "rgba(0,156,222," + ((1 - Math.sqrt(md) / 180) * .55).toFixed(3) + ")";
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke();
      }
    }
    for (i = 0; i < pontos.length; i++) {
      var s = pontos[i], brilho = .55 + Math.sin(t / 900 + s.f) * .35;
      ctx.fillStyle = "rgba(232,247,255," + brilho.toFixed(3) + ")";
      ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2); ctx.fill();
    }
  }
  function laco(t) {
    if (!ativo) { quadro = null; return; }
    desenhar(t);
    quadro = requestAnimationFrame(laco);
  }
  function retomar() { if (!quadro && ativo && !document.hidden) quadro = requestAnimationFrame(laco); }
  medir();
  desenhar(0);
  canvas.classList.add("pronto");
  retomar();
  var tempo;
  addEventListener("resize", function () { clearTimeout(tempo); tempo = setTimeout(medir, 200); });
  document.addEventListener("visibilitychange", function () { if (document.hidden) ativo = false; else { ativo = true; retomar(); } });
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (es) { ativo = es[0].isIntersecting; retomar(); }).observe(secao);
  }
  if (matchMedia("(pointer: fine)").matches) {
    secao.addEventListener("pointermove", function (e) { var r = secao.getBoundingClientRect(); mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top; });
    secao.addEventListener("pointerleave", function () { mouse.x = mouse.y = -999; });
  }
})();
