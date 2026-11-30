/* Visage Concept: código comum a todas as páginas (início, blog, páginas de serviço e 404).
   1. WhatsApp: monta o link dos botões [data-zap] e conta o clique (dataLayer, ClickMetrics e Google Ads);
      "Como chegar" ([data-rota]) também conta no ClickMetrics e no Google Ads.
   2. Aviso de cookies (LGPD): só o botão Aceitar (decisão do Maraca em 30/11/2026). O aceite fica no
      navegador e libera o pixel do ClickMetrics e o Google Ads; sem o aceite, nada é medido.
   3. Menu do celular, janela de privacidade e barra fixa "Entrar em contato" nas páginas internas.
   O número do WhatsApp fica na constante ZAP, logo abaixo. */
(() => {
  const d = document, root = d.documentElement;
  const $ = (s, el = d) => el.querySelector(s), $$ = (s, el = d) => [...el.querySelectorAll(s)];
  const reduz = matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* chama o pixel do ClickMetrics (o trecho do <head> cria a fila antes de o px.js chegar) */
  const cm = (...a) => { try { if (typeof window.cm === "function") return window.cm(...a); } catch (e) {} };
  /* Google Ads: conversões da conta Visage Concept (408-657-2786); o trecho do <head> cria o gtag e o visageGoogle */
  const GADS = "AW-18440054276";
  const CONV = { whatsapp: GADS + "/5VE8COX9nsIdEITM89hE", rota: GADS + "/RCjgCOiPo8IdEITM89hE" };
  const conversao = (qual) => {
    if (!(escolha && escolha.marketing)) return;
    try { if (typeof window.gtag === "function") window.gtag("event", "conversion", { send_to: CONV[qual], transport_type: "beacon" }); } catch (e) {}
  };

  /* ───────── 2 · consentimento ───────── */
  const CHAVE = "visage_consentimento", VALIDADE = 365 * 864e5; /* a escolha vale por 12 meses */
  const le = () => {
    try {
      const c = JSON.parse(localStorage.getItem(CHAVE) || "null");
      /* só vale o aceite completo: quem recusou no aviso antigo (até 30/11/2026) vê o aviso de novo */
      if (c && c.v === 1 && c.analytics && c.marketing && Date.now() - Date.parse(c.em) < VALIDADE) return c;
    } catch (e) {}
    return null;
  };
  let escolha = le();
  /* com a escolha salva, o trecho do <head> já mandou a visita desta página */
  let visitaContada = !!(escolha && escolha.analytics);

  const decide = (analytics, marketing) => {
    escolha = { v: 1, analytics: !!analytics, marketing: !!marketing, em: new Date().toISOString() };
    try { localStorage.setItem(CHAVE, JSON.stringify(escolha)); } catch (e) {}
    cm("consent", { analytics: escolha.analytics, marketing: escolha.marketing });
    if (escolha.analytics && !visitaContada) { visitaContada = true; cm("page"); }
    /* sem a medição, os códigos que o pixel guardou no navegador são apagados */
    if (!escolha.analytics) { try { ["_cm_aid", "_cm_vc", "_cm_touch"].forEach((k) => localStorage.removeItem(k)); } catch (e) {} }
    /* Google Ads só com marketing; sem ele, os cookies do Google Ads (_gcl_*) também são apagados */
    try { if (typeof window.visageGoogle === "function") window.visageGoogle(escolha.marketing); } catch (e) {}
    if (!escolha.marketing) {
      d.cookie.split(";").map((c) => c.split("=")[0].trim()).filter((n) => n.startsWith("_gcl_")).forEach((n) => {
        ["", "; domain=" + location.hostname, "; domain=." + location.hostname.replace(/^www\./, "")].forEach((dom) => {
          d.cookie = n + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + dom;
        });
      });
    }
  };

  /* ───────── 1 · WhatsApp ───────── */
  const ZAP = "5584998344799";
  const MSG = {
    geral: (o) => `Olá! Vim pelo site e quero marcar um horário. [site · ${o}]`,
    pessoa: (o, n) => `Olá! Vim pelo site e quero marcar um horário com o ${n}. [site · ${o}]`,
  };
  window.dataLayer = window.dataLayer || [];
  $$("[data-zap]").forEach((a) => {
    const o = a.dataset.orig || "site";
    const msg = a.dataset.zap === "pessoa" ? MSG.pessoa(o, a.dataset.nome) : MSG.geral(o);
    a.href = "https://wa.me/" + ZAP + "?text=" + encodeURIComponent(msg);
    a.target = "_blank"; a.rel = "noopener";
    a.addEventListener("click", () => {
      try { window.dataLayer.push({ event: "contato_whatsapp", origem: o }); } catch (e) {}
      const props = { origem: o, tipo: a.dataset.zap || "geral" };
      if (a.dataset.nome) props.profissional = a.dataset.nome;
      cm("track", "whatsapp_click", props);
      conversao("whatsapp");
      /* O pixel junta os eventos e manda 300 ms depois, ou quando a página é escondida ("pagehide").
         O WhatsApp tira a pessoa da página na hora; o aviso de pagehide faz o pixel mandar já. */
      if (escolha && escolha.analytics) { try { window.dispatchEvent(new Event("pagehide")); } catch (e) {} }
    });
  });
  /* "Como chegar" e "Abrir no Google Maps" (links [data-rota]): conversão secundária no Google Ads e evento no ClickMetrics */
  $$("[data-rota]").forEach((a) => a.addEventListener("click", () => {
    cm("track", "como_chegar", { origem: a.dataset.rota });
    conversao("rota");
  }));

  /* ───────── 2 · aviso de cookies ───────── */
  const CSS = `
.cks{position:fixed;z-index:50;left:var(--gl,20px);right:var(--gr,20px);bottom:calc(12px + env(safe-area-inset-bottom,0px));
  background:rgba(19,16,13,.97);color:var(--claro,#F3EEE7);border:1px solid var(--fio-claro,rgba(243,238,231,.16));
  box-shadow:0 18px 50px rgba(0,0,0,.35);font:400 14.5px/1.55 var(--sans,system-ui,sans-serif);
  opacity:0;transform:translateY(14px);transition:opacity .5s ease,transform .6s cubic-bezier(.2,.7,.1,1),bottom .5s cubic-bezier(.2,.7,.1,1)}
.cks.on{opacity:1;transform:none}
.cks-in{display:grid;gap:8px;padding:14px 16px 16px;max-height:min(78vh,640px);overflow:auto}
.cks-t{margin:0;font:500 11px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.3em;text-transform:uppercase;color:var(--cobre-luz,#D6A57C)}
.cks-d{margin:0;font-size:14px;line-height:1.5;color:var(--claro-2,rgba(243,238,231,.75))}
.cks-mais{background:none;border:0;padding:0;font:inherit;color:var(--claro,#F3EEE7);text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.cks-acoes{display:flex;gap:10px;margin-top:2px}
.cks .bt{display:inline-flex;align-items:center;justify-content:center;flex:1 1 0;min-height:46px;padding:8px 16px;border:1px solid;border-radius:0;cursor:pointer;
  font:500 11.5px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.18em;text-transform:uppercase;transition:background .3s,color .3s,border-color .3s}
.cks .bt-claro{background:var(--claro,#F3EEE7);color:var(--noite,#13100D);border-color:var(--claro,#F3EEE7)}
.cks .bt-claro:hover{background:var(--cobre-luz,#D6A57C);border-color:var(--cobre-luz,#D6A57C)}
.cks :focus-visible{outline:2px solid var(--cobre-luz,#D6A57C);outline-offset:3px}
@media (min-width:760px){
  .cks{right:auto;width:440px;bottom:calc(24px + env(safe-area-inset-bottom,0px))}
  .cks-in{padding:18px 22px 20px;gap:12px}
}
@media (prefers-reduced-motion:reduce){.cks{transition:none}}`;

  let aviso = null;
  const montaAviso = () => {
    if (aviso) return aviso;
    const st = d.createElement("style"); st.textContent = CSS; d.head.append(st);
    aviso = d.createElement("section");
    aviso.className = "cks"; aviso.id = "cks"; aviso.hidden = true;
    aviso.setAttribute("aria-labelledby", "cks-t");
    aviso.innerHTML = `<div class="cks-in">
  <p class="cks-t" id="cks-t">Cookies e medição</p>
  <p class="cks-d">Com a sua permissão, medimos as visitas para saber quais páginas e botões são mais usados.</p>
  <p class="cks-d"><button type="button" class="cks-mais" data-priv>Como cuidamos dos dados</button></p>
  <div class="cks-acoes">
    <button type="button" class="bt bt-claro" data-cks="aceitar">Aceitar</button>
  </div>
</div>`;
    d.body.prepend(aviso);
    $('[data-cks="aceitar"]', aviso).addEventListener("click", () => {
      decide(true, true);
      aviso.classList.remove("on");
      setTimeout(() => { aviso.hidden = true; }, reduz ? 0 : 450);
    });
    /* no celular, o aviso sobe junto com a barra "Entrar em contato" para não cobri-la */
    const barra = $("#barra-cel");
    if (barra && "MutationObserver" in window) {
      const ajusta = () => {
        const vis = barra.classList.contains("vis") && getComputedStyle(barra).display !== "none";
        aviso.style.bottom = vis ? `calc(${barra.offsetHeight + 10}px + env(safe-area-inset-bottom, 0px))` : "";
      };
      new MutationObserver(ajusta).observe(barra, { attributes: true, attributeFilter: ["class"] });
      addEventListener("resize", ajusta, { passive: true });
      ajusta();
    }
    return aviso;
  };
  const mostraAviso = () => {
    const a = montaAviso();
    a.hidden = false;
    requestAnimationFrame(() => requestAnimationFrame(() => a.classList.add("on")));
  };
  /* primeira visita: no início o aviso espera a abertura de cinema terminar */
  if (!escolha) {
    const intro = $("#intro");
    if (!intro || reduz || root.classList.contains("hero-pronto")) mostraAviso();
    else {
      const mo = new MutationObserver(() => { if (root.classList.contains("hero-pronto")) { mo.disconnect(); setTimeout(() => mostraAviso(), 900); } });
      mo.observe(root, { attributes: true, attributeFilter: ["class"] });
    }
  }

  /* ───────── 3 · menu do celular ───────── */
  const btMenu = $("#bt-menu"), menu = $("#menu-cel");
  if (btMenu && menu) {
    const fechaMenu = () => { root.classList.remove("menu-aberto"); btMenu.setAttribute("aria-expanded", "false"); };
    btMenu.addEventListener("click", () => {
      const ab = root.classList.toggle("menu-aberto");
      btMenu.setAttribute("aria-expanded", String(ab));
    });
    $$("a", menu).forEach((a) => a.addEventListener("click", fechaMenu));
    d.addEventListener("keydown", (e) => { if (e.key === "Escape") fechaMenu(); });
  }

  /* ───────── 3 · privacidade ───────── */
  const priv = $("#priv");
  if (priv && priv.showModal) {
    $$("#bt-priv, [data-priv]").forEach((b) => b.addEventListener("click", () => { if (!priv.open) priv.showModal(); }));
    const fechaPriv = $("#fecha-priv"); if (fechaPriv) fechaPriv.addEventListener("click", () => priv.close());
    priv.addEventListener("click", (e) => { if (e.target === priv) priv.close(); });
  }

  /* ───────── 3 · barra fixa nas páginas internas (no início, o script da página cuida dela) ───────── */
  const barra = $("#barra-cel");
  if (barra && !$("#inicio")) {
    const perto = new Set();
    const atualiza = () => barra.classList.toggle("vis", scrollY > 320 && !perto.size);
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((es) => { es.forEach((e) => e.isIntersecting ? perto.add(e.target) : perto.delete(e.target)); atualiza(); });
      $$(".chamada, .rodape").forEach((el) => io.observe(el));
    }
    addEventListener("scroll", atualiza, { passive: true });
    atualiza();
  }
})();
