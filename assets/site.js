/* Visage Concept: código comum a todas as páginas (início, blog, páginas de serviço e 404).
   1. WhatsApp: monta o link dos botões [data-zap] e conta o clique (dataLayer, ClickMetrics e Google Ads);
      "Como chegar" ([data-rota]) também conta no ClickMetrics e no Google Ads.
   2. Aviso de cookies (LGPD): Aceitar, Recusar e Personalizar; a escolha fica no navegador
      e é repassada ao pixel do ClickMetrics, que só mede depois do aceite, e ao Google Ads,
      que só é carregado depois do aceite de marketing.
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
      if (c && c.v === 1 && Date.now() - Date.parse(c.em) < VALIDADE) return c;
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
.cks-cab{display:flex;align-items:center;justify-content:space-between;gap:12px}
.cks-t{margin:0;font:500 11px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.3em;text-transform:uppercase;color:var(--cobre-luz,#D6A57C)}
.cks-d{margin:0;font-size:14px;line-height:1.5;color:var(--claro-2,rgba(243,238,231,.75))}
.cks-mais{background:none;border:0;padding:0;font:inherit;color:var(--claro,#F3EEE7);text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.cks-pref{display:grid;gap:10px;border-top:1px solid var(--fio-claro,rgba(243,238,231,.16));padding-top:12px}
.cks-op{display:grid;grid-template-columns:auto 1fr;gap:12px;align-items:start;cursor:pointer;color:var(--claro-2,rgba(243,238,231,.75));font-size:14px;line-height:1.45}
.cks-op input{width:20px;height:20px;margin:1px 0 0;accent-color:var(--cobre-luz,#D6A57C);cursor:pointer}
.cks-op b{display:block;font-weight:500;color:var(--claro,#F3EEE7);font-size:14.5px}
.cks-acoes{display:flex;gap:10px;margin-top:2px}
.cks .bt{display:inline-flex;align-items:center;justify-content:center;flex:1 1 0;min-height:46px;padding:8px 16px;border:1px solid;border-radius:0;cursor:pointer;
  font:500 11.5px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.18em;text-transform:uppercase;transition:background .3s,color .3s,border-color .3s}
.cks .bt-claro{background:var(--claro,#F3EEE7);color:var(--noite,#13100D);border-color:var(--claro,#F3EEE7)}
.cks .bt-claro:hover{background:var(--cobre-luz,#D6A57C);border-color:var(--cobre-luz,#D6A57C)}
.cks .bt-linha{background:transparent;color:var(--claro,#F3EEE7);border-color:rgba(243,238,231,.55)}
.cks .bt-linha:hover{background:var(--claro,#F3EEE7);color:var(--noite,#13100D);border-color:var(--claro,#F3EEE7)}
.cks-link{flex:none;min-height:32px;background:none;border:0;padding:4px 0;cursor:pointer;color:var(--claro,#F3EEE7);
  font:500 10.5px/1.3 var(--sans,system-ui,sans-serif);letter-spacing:.22em;text-transform:uppercase;text-decoration:underline;text-underline-offset:5px}
.cks :focus-visible{outline:2px solid var(--cobre-luz,#D6A57C);outline-offset:3px}
@media (min-width:760px){
  .cks{right:auto;width:440px;bottom:calc(24px + env(safe-area-inset-bottom,0px))}
  .cks-in{padding:18px 22px 20px;gap:12px}
}
@media (prefers-reduced-motion:reduce){.cks{transition:none}}`;

  let aviso = null, voltaFoco = null;
  const montaAviso = () => {
    if (aviso) return aviso;
    const st = d.createElement("style"); st.textContent = CSS; d.head.append(st);
    aviso = d.createElement("section");
    aviso.className = "cks"; aviso.id = "cks"; aviso.hidden = true;
    aviso.setAttribute("aria-labelledby", "cks-t");
    aviso.innerHTML = `<div class="cks-in">
  <div class="cks-cab">
    <p class="cks-t" id="cks-t">Cookies e medição</p>
    <button type="button" class="cks-link" data-cks="personalizar" aria-expanded="false" aria-controls="cks-pref">Personalizar</button>
  </div>
  <p class="cks-d">Com a sua permissão, medimos as visitas para saber quais páginas e botões são mais usados.</p>
  <p class="cks-d"><button type="button" class="cks-mais" data-priv>Como cuidamos dos dados</button></p>
  <div class="cks-pref" id="cks-pref" hidden>
    <label class="cks-op"><input type="checkbox" id="cks-an"><span><b>Medição de visitas</b>Páginas vistas, botões tocados e de onde veio a visita, sem identificar você pelo nome.</span></label>
    <label class="cks-op"><input type="checkbox" id="cks-mk"><span><b>Marketing</b>Liga a visita ao anúncio que trouxe você até aqui. Só funciona junto com a medição.</span></label>
  </div>
  <div class="cks-acoes">
    <button type="button" class="bt bt-claro" data-cks="aceitar">Aceitar</button>
    <button type="button" class="bt bt-claro" data-cks="salvar" hidden>Salvar escolha</button>
    <button type="button" class="bt bt-linha" data-cks="recusar">Recusar</button>
  </div>
</div>`;
    d.body.prepend(aviso);
    const pref = $("#cks-pref", aviso), an = $("#cks-an", aviso), mk = $("#cks-mk", aviso);
    const btPers = $('[data-cks="personalizar"]', aviso), btSalvar = $('[data-cks="salvar"]', aviso), btAceitar = $('[data-cks="aceitar"]', aviso);
    aviso.abrePref = () => {
      an.checked = !!(escolha && escolha.analytics); mk.checked = !!(escolha && escolha.marketing);
      pref.hidden = false; btPers.hidden = true; btPers.setAttribute("aria-expanded", "true"); btSalvar.hidden = false; btAceitar.hidden = true;
    };
    const fecha = () => {
      aviso.classList.remove("on");
      setTimeout(() => { aviso.hidden = true; }, reduz ? 0 : 450);
      const alvo = voltaFoco; voltaFoco = null;
      if (alvo && alvo.isConnected) alvo.focus();
    };
    aviso.addEventListener("click", (e) => {
      const b = e.target.closest("[data-cks]"); if (!b) return;
      const acao = b.dataset.cks;
      if (acao === "personalizar") { aviso.abrePref(); an.focus(); return; }
      if (acao === "aceitar") decide(true, true);
      else if (acao === "recusar") decide(false, false);
      else if (acao === "salvar") decide(an.checked, mk.checked);
      fecha();
    });
    /* Esc fecha sem mudar nada, só quando a pessoa já tinha escolhido antes */
    aviso.addEventListener("keydown", (e) => { if (e.key === "Escape" && escolha) { e.stopPropagation(); fecha(); } });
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
  const mostraAviso = (comPref) => {
    const a = montaAviso();
    if (comPref) a.abrePref();
    a.hidden = false;
    requestAnimationFrame(() => requestAnimationFrame(() => a.classList.add("on")));
  };
  /* "Preferências de cookies" no rodapé (e na janela de privacidade) reabre o aviso com as opções */
  $$("[data-cookies]").forEach((b) => b.addEventListener("click", () => {
    const p = $("#priv"); if (p && p.open) p.close();
    voltaFoco = b; mostraAviso(true);
    setTimeout(() => { const an = $("#cks-an"); if (an) an.focus(); }, 60);
  }));
  /* primeira visita: no início o aviso espera a abertura de cinema terminar */
  if (!escolha) {
    const intro = $("#intro");
    if (!intro || reduz || root.classList.contains("hero-pronto")) mostraAviso(false);
    else {
      const mo = new MutationObserver(() => { if (root.classList.contains("hero-pronto")) { mo.disconnect(); setTimeout(() => mostraAviso(false), 900); } });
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
