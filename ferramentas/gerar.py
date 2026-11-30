#!/usr/bin/env python3
"""Gerador do blog e das páginas de serviço da Visage Concept (só biblioteca padrão).

Uso, na pasta do repositório:
    python ferramentas/gerar.py --conteudo "C:\\Users\\Matbu\\Documents\\FORGET\\Visage Concept\\seo-2026-11"

Opções:
    --site <pasta>     onde escrever (padrão: este repositório). Útil para testar numa cópia.
    --hoje AAAA-MM-DD  data de referência (padrão: hoje). Texto com publicado_em no futuro fica de fora.

Entrada: <conteudo>/posts/*.md e <conteudo>/paginas/*.md, Markdown com frontmatter (modelo em README.md).
Saída, dentro do site:
    blog/<slug>/index.html          um por texto, com capa.jpg para redes sociais (recorte da foto de capa ou, sem
                                    foto, capa tipográfica se o Pillow estiver instalado)
Fotos do blog: ferramentas/fotos-blog.json liga cada texto à foto de capa e às fotos do meio do texto; as versões
otimizadas ficam em img/blog/ e saem do ferramentas/fotos_blog.py (rodar antes deste).
    blog/index.html                 Diário: textos por grupo e por data
    blog/<grupo>/index.html         página do grupo, quando o grupo tem 3 textos ou mais
    blog/feed.xml                   RSS
    <slug>/index.html               uma por página de serviço
    sitemap.xml e robots.txt        refeitos com todas as URLs
    index.html                      só a região do Diário (entre <!-- diario:inicio --> e <!-- diario:fim -->)
                                    e a versão de assets/site.js; o resto do início não é tocado.
Topo, menu, rodapé, pixel e janela de privacidade vêm do próprio index.html (marcas <!-- comum:... -->),
então mudar o início muda todas as páginas na próxima geração.
Campos internos do frontmatter (lacuna_serp, imagem_capa_ideia, intencao) nunca vão para o HTML.
"""
import argparse, datetime as dt, hashlib, html, json, math, os, re, shutil, subprocess, sys, unicodedata
from email.utils import format_datetime

DOMINIO = "https://visageconcept.com.br"
MARCA_GERADOR = '<meta name="generator" content="visage-gerar">'
RESERVADOS = {"blog", "img", "video", "assets", "ferramentas", "_entrada", "index", "404", "favicon", "sitemap", "robots"}
POR_PAGINA_INICIO = 6          # textos no Diário da página inicial
MIN_GRUPO_PAGINA = 3           # grupo com essa quantidade de textos ganha página própria
LIGACAO = {"a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na", "nos", "nas", "para", "com", "por", "um", "uma"}
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
ENDERECO_HTML = "Portugal Center, loja 16<br>Av. Sen. Salgado Filho, 2190<br>Lagoa Nova, Natal/RN"
MAPA = "https://www.google.com/maps/search/?api=1&amp;query=Visage%20Concept%2C%20Av.%20Sen.%20Salgado%20Filho%2C%202190%2C%20Natal"
ID_BARBEARIA = DOMINIO + "/#barbearia"

avisos, erros = [], []
def aviso(arq, msg): avisos.append(f"AVISO  {arq}: {msg}")
def erro(arq, msg): erros.append(f"ERRO   {arq}: {msg}")
esc = lambda s: html.escape(str(s), quote=True)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def slugify(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = sem_acento(s).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "secao"


def nome_grupo(cluster):
    """O mapa de conteúdo numera os grupos ("C1 Visagismo e formato de rosto"); na tela vai só o nome."""
    return re.sub(r"^[A-Za-z]{1,2}\d{1,2}\s*[-–—·:.]?\s+", "", cluster.strip()) or cluster.strip()


def data_br(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


# ───────────────────────── frontmatter ─────────────────────────
def le_valor(v):
    v = v.strip()
    if not v:
        return ""
    if v[0] == "[":
        try:
            return [str(x) for x in json.loads(v)]
        except Exception:
            return [x.strip().strip("\"'") for x in v.strip("[]").split(",") if x.strip()]
    if v[0] == '"':
        try:
            return json.loads(v)
        except Exception:
            return v.strip('"')
    if v[0] == "'":
        return v[1:-1].replace("''", "'") if v.endswith("'") else v[1:]
    return re.sub(r"\s+#.*$", "", v)


def frontmatter(texto, arq):
    texto = texto.lstrip("\ufeff")
    m = re.match(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?(.*)$", texto, re.S)
    if not m:
        erro(arq, "não começa com o frontmatter entre linhas ---")
        return {}, texto
    dados, chave = {}, None
    for linha in m.group(1).splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s+-\s+(.*)$", linha)
        if item and chave:
            if not isinstance(dados.get(chave), list):
                dados[chave] = []
            dados[chave].append(le_valor(item.group(1)))
            continue
        kv = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", linha)
        if not kv:
            aviso(arq, f"linha do frontmatter ignorada: {linha.strip()[:60]}")
            continue
        chave = kv.group(1)
        dados[chave] = le_valor(kv.group(2))
    return dados, m.group(2)


# ───────────────────────── Markdown mínimo ─────────────────────────
class Contexto:
    """Liga os links internos e o WhatsApp ao site."""
    def __init__(self, arq, origem, posts, paginas):
        self.arq, self.origem, self.posts, self.paginas = arq, origem, posts, paginas
        self.ids, self.h2, self.h1 = set(), [], None

    def ancora(self, texto):
        base = slugify(texto)[:60].strip("-") or "secao"
        i, a = 2, base
        while a in self.ids:
            a = f"{base}-{i}"; i += 1
        self.ids.add(a)
        return a

    def link(self, url, texto_html):
        u = html.unescape(url).strip()
        if re.match(r"^(https?://)?(wa\.me|api\.whatsapp\.com|chat\.whatsapp\.com)\b|^whatsapp:?$", u, re.I):
            return f'<a href="/#visite" data-zap="geral" data-orig="{esc(self.origem)}-texto">{texto_html}</a>'
        if u.startswith(DOMINIO):
            u = u[len(DOMINIO):] or "/"
        if u in ("/#visite", "#visite"):
            return f'<a href="/#visite" data-zap="geral" data-orig="{esc(self.origem)}-texto">{texto_html}</a>'
        if re.match(r"^(https?:)?//", u):
            return f'<a href="{esc(u)}" target="_blank" rel="noopener">{texto_html}</a>'
        if u.startswith(("mailto:", "tel:")):
            return f'<a href="{esc(u)}">{texto_html}</a>'
        if not u.startswith(("/", "#")):
            alvo = u.strip("/").split("#")[0]
            u = (f"/{alvo}/" if alvo in self.paginas else f"/blog/{alvo}/") + (("#" + u.split("#", 1)[1]) if "#" in u else "")
        caminho, _, frag = u.partition("#")
        if caminho != "/" and not caminho.endswith("/") and "." not in caminho.rsplit("/", 1)[-1]:
            caminho += "/"
        m = re.match(r"^/blog/([^/]+)/$", caminho)
        if m and m.group(1) not in self.posts:
            aviso(self.arq, f"link para um texto que não existe (ou não foi publicado): {caminho}")
        m = re.match(r"^/([^/]+)/$", caminho)
        if m and m.group(1) not in RESERVADOS and m.group(1) not in self.paginas:
            aviso(self.arq, f"link para uma página que não existe: {caminho}")
        return f'<a href="{esc(caminho + ("#" + frag if frag else ""))}">{texto_html}</a>'


def inline(t, ctx):
    t = esc(t)
    guardados = []
    def guarda(h):
        guardados.append(h); return f"\x00{len(guardados) - 1}\x00"
    t = re.sub(r"`([^`]+)`", lambda m: guarda(f"<code>{m.group(1)}</code>"), t)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+&quot;.*?&quot;)?\)",
               lambda m: guarda(f'<img src="{m.group(2)}" alt="{m.group(1)}" loading="lazy" decoding="async">'), t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+&quot;.*?&quot;)?\)", lambda m: guarda(ctx.link(m.group(2), inline_simples(m.group(1)))), t)
    t = inline_simples(t)
    t = re.sub(r"(?: {2,}|\\)\n", "<br>\n", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: guardados[int(m.group(1))], t)


def inline_simples(t):
    t = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w])__(?=\S)(.+?)(?<=\S)__(?![\w])", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"(?<![\w])_(?=\S)(.+?)(?<=\S)_(?![\w])", r"<em>\1</em>", t)
    return t


RE_TITULO = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
RE_ITEM = re.compile(r"^(\s*)([-*+]|\d{1,3}[.)])\s+(.*)$")
RE_HR = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
RE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")


def comeca_bloco(linhas, i):
    l = linhas[i]
    return bool(RE_TITULO.match(l) or RE_ITEM.match(l) or RE_HR.match(l) or l.lstrip().startswith((">", "```"))
                or ("|" in l and i + 1 < len(linhas) and RE_SEP.match(linhas[i + 1])))


def celulas(l):
    l = l.strip()
    if l.startswith("|"): l = l[1:]
    if l.endswith("|") and not l.endswith("\\|"): l = l[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", l)]


def lista_html(itens, k, ctx):
    ordenada = itens[k][1]
    base = itens[k][0]
    abre = "<ol>" if ordenada else "<ul>"
    if ordenada:
        n = int(re.match(r"\d+", itens[k][3]).group())
        if n != 1: abre = f'<ol start="{n}">'
    out = [abre]
    while k < len(itens) and itens[k][0] >= base:
        if itens[k][1] != ordenada and itens[k][0] == base:
            break
        ind, _, txt, _ = itens[k]
        li = inline(txt, ctx); k += 1
        while k < len(itens) and itens[k][0] > ind:
            sub, k = lista_html(itens, k, ctx)
            li += sub
        out.append(f"<li>{li}</li>")
    out.append("</ol>" if ordenada else "</ul>")
    return "".join(out), k


def markdown(texto, ctx):
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    linhas = texto.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    out, i = [], 0
    while i < len(linhas):
        l = linhas[i]
        if not l.strip():
            i += 1; continue
        m = RE_TITULO.match(l)
        if m:
            nivel, txt = len(m.group(1)), m.group(2)
            if nivel == 1:
                if ctx.h1 is None:
                    ctx.h1 = txt; i += 1; continue
                aviso(ctx.arq, f"mais de um título H1; virou H2: {txt[:50]}")
                nivel = 2
            conteudo = inline(txt, ctx)
            if nivel == 2:
                a = ctx.ancora(txt); ctx.h2.append((a, re.sub(r"<[^>]+>", "", conteudo)))
                out.append(f'<h2 id="{a}">{conteudo}</h2>')
            elif nivel == 3:
                out.append(f'<h3 id="{ctx.ancora(txt)}">{conteudo}</h3>')
            else:
                out.append(f"<h4>{conteudo}</h4>")
            i += 1; continue
        if RE_HR.match(l):
            out.append("<hr>"); i += 1; continue
        if l.lstrip().startswith("```"):
            j = i + 1; codigo = []
            while j < len(linhas) and not linhas[j].lstrip().startswith("```"):
                codigo.append(linhas[j]); j += 1
            out.append("<pre><code>" + esc("\n".join(codigo)) + "</code></pre>"); i = j + 1; continue
        if l.lstrip().startswith(">"):
            bloco = []
            while i < len(linhas) and linhas[i].strip() and (linhas[i].lstrip().startswith(">") or not comeca_bloco(linhas, i)):
                bloco.append(re.sub(r"^\s*>\s?", "", linhas[i])); i += 1
            sub = Contexto(ctx.arq, ctx.origem, ctx.posts, ctx.paginas); sub.h1 = ""; sub.ids = ctx.ids
            out.append("<blockquote>" + markdown("\n".join(bloco), sub) + "</blockquote>"); continue
        if "|" in l and i + 1 < len(linhas) and RE_SEP.match(linhas[i + 1]):
            cab = celulas(l)
            al = []
            for c in celulas(linhas[i + 1]):
                al.append("centro" if c.startswith(":") and c.endswith(":") else "dir" if c.endswith(":") else "")
            i += 2; corpo = []
            while i < len(linhas) and linhas[i].strip() and "|" in linhas[i]:
                corpo.append(celulas(linhas[i])); i += 1
            attr = lambda k: f' data-al="{al[k]}"' if k < len(al) and al[k] else ""
            th = "".join(f'<th scope="col"{attr(k)}>{inline(c, ctx)}</th>' for k, c in enumerate(cab))
            trs = "".join("<tr>" + "".join(f"<td{attr(k)}>{inline(c, ctx)}</td>" for k, c in enumerate(r)) + "</tr>" for r in corpo)
            out.append(f'<div class="tabela"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'); continue
        if RE_ITEM.match(l):
            itens = []
            while i < len(linhas):
                li = linhas[i]; mi = RE_ITEM.match(li)
                if mi:
                    itens.append([len(mi.group(1)), mi.group(2)[0].isdigit(), mi.group(3), mi.group(2)]); i += 1
                elif not li.strip():
                    j = i
                    while j < len(linhas) and not linhas[j].strip(): j += 1
                    if j < len(linhas) and RE_ITEM.match(linhas[j]): i = j; continue
                    break
                elif itens and (li.startswith("  ") or not comeca_bloco(linhas, i)):
                    itens[-1][2] += " " + li.strip(); i += 1
                else:
                    break
            k = 0
            while k < len(itens):
                h, k = lista_html(itens, k, ctx); out.append(h)
            continue
        par = [l.strip() + ("  " if l.endswith("  ") else "")]
        i += 1
        while i < len(linhas) and linhas[i].strip() and not comeca_bloco(linhas, i):
            par.append(linhas[i].strip() + ("  " if linhas[i].endswith("  ") else "")); i += 1
        out.append("<p>" + inline("\n".join(par), ctx) + "</p>")
    return "\n".join(out)


def texto_puro(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


# ───────────────────────── leitura do conteúdo ─────────────────────────
CAMPOS_POST = ["id", "titulo_seo", "descricao", "slug", "palavra_chave", "cluster", "tipo", "autor", "atualizado_em", "publicado_em", "imagem_capa_alt"]
CAMPOS_PAGINA = CAMPOS_POST[:] + ["servico", "preco_texto"]


def le_data(v, arq, campo):
    try:
        return dt.date.fromisoformat(str(v))
    except Exception:
        erro(arq, f"{campo} tem de ser AAAA-MM-DD (veio {v!r})")
        return None


def le_pasta(pasta, tipo):
    itens = []
    if not os.path.isdir(pasta):
        return itens
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith(".md") or nome.startswith(("_", ".")):
            continue
        arq = os.path.join(pasta, nome)
        dados, corpo = frontmatter(open(arq, encoding="utf-8").read(), nome)
        if not dados:
            continue
        obrig = CAMPOS_PAGINA if tipo == "pagina" else CAMPOS_POST
        faltam = [c for c in obrig if not str(dados.get(c, "")).strip()]
        if faltam:
            erro(nome, "faltam campos: " + ", ".join(faltam)); continue
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", dados["slug"]):
            erro(nome, f"slug inválido: {dados['slug']!r} (só letras minúsculas sem acento, números e hífen)"); continue
        if tipo == "pagina" and dados["tipo"] != "pagina_local":
            erro(nome, 'página de serviço precisa de tipo: "pagina_local"'); continue
        if tipo == "post" and dados["tipo"] not in ("pilar", "satelite"):
            erro(nome, f'tipo tem de ser "pilar" ou "satelite" (veio {dados["tipo"]!r})'); continue
        pub, atu = le_data(dados["publicado_em"], nome, "publicado_em"), le_data(dados["atualizado_em"], nome, "atualizado_em")
        if not pub or not atu:
            continue
        if not 50 <= len(dados["titulo_seo"]) <= 65:
            aviso(nome, f"titulo_seo com {len(dados['titulo_seo'])} caracteres (o ideal é 50 a 60)")
        if not 120 <= len(dados["descricao"]) <= 160:
            aviso(nome, f"descricao com {len(dados['descricao'])} caracteres (o ideal é 130 a 150)")
        dados["cluster"] = nome_grupo(dados["cluster"])
        dados.update(arquivo=nome, corpo=corpo, pub=pub, atu=max(pub, atu), tipo_item=tipo)
        itens.append(dados)
    return itens


def carta_da_home(home):
    """Preços da carta de serviços do início: nome -> (nome na tela, preço principal, todos os valores do item).
    "Todos os valores" inclui as variações (sobrancelha na navalha R$ 40 e na cera R$ 60, por exemplo)."""
    carta = {}
    for li in re.findall(r'<li class="item"[^>]*>(.*?)</li>', home, re.S):
        m = re.search(r'<span class="nome">(.*?)</span>.*?<span class="preco">(.*?)</span>', li, re.S)
        if m:
            valores = {v.rstrip(".,") for v in re.findall(r"R\$\s*([\d.,]+)", texto_puro(li))}
            carta[norm(m.group(1))] = (texto_puro(m.group(1)), texto_puro(m.group(2)), valores)
    return carta


def confere_corpo(p, carta):
    """Tabela de preços no texto ("| Corte | a partir de R$ 90 |"): quando a 1ª coluna é um serviço da carta,
    os valores da linha têm de existir na carta. Menção solta no meio do texto não é conferida (pode ser preço de mercado)."""
    for linha in p["corpo"].splitlines():
        if not linha.strip().startswith("|"):
            continue
        cel = celulas(linha)
        item = carta.get(norm(cel[0])) if cel else None
        if not item:
            continue
        for v in re.findall(r"R\$\s*([\d.,]+)", " ".join(cel[1:])):
            if v.rstrip(".,") not in item[2]:
                aviso(p["arquivo"], f"tabela: preço de {item[0]} (R$ {v}) não bate com a carta ({item[1]})")


def norm(s):
    return re.sub(r"\s+", " ", sem_acento(texto_puro(s)).lower()).strip()


def confere_precos(p, carta):
    """Acha os serviços da carta citados no preco_texto ("Corte a partir de R$ 90 · Barba R$ 90") e confere cada valor."""
    txt, achou = norm(p["preco_texto"]), False
    for nome, (nome_tela, preco, valores) in carta.items():
        for m in re.finditer(r"\b%s\b\s*[:\-–]?\s*((?:a partir de|cada)\s+)?r\$\s*([\d.,]+)" % re.escape(nome), txt):
            achou = True
            if m.group(2).rstrip(".,") not in valores:
                erro(p["arquivo"], f"preço de {nome_tela} diferente da carta: carta diz {preco!r}, a página diz {m.group(0)!r}")
            elif bool(m.group(1)) != ("a partir de" in norm(preco) or "cada" in norm(preco)):
                aviso(p["arquivo"], f"{nome_tela}: na carta é {preco!r}; confira o 'a partir de'/'cada' em {p['preco_texto']!r}")
    return achou


def preco_ld(txt):
    nums = [float(n.replace(".", "").replace(",", ".")) for n in re.findall(r"R\$\s*([\d.]+(?:,\d{1,2})?)", txt)]
    if not nums:
        return None
    nums = [int(n) if n.is_integer() else n for n in nums]
    if "a partir" in txt.lower():
        return {"@type": "Offer", "priceCurrency": "BRL", "priceSpecification": {"@type": "PriceSpecification", "minPrice": nums[0], "priceCurrency": "BRL"}}
    if len(nums) >= 2:
        return {"@type": "Offer", "priceCurrency": "BRL", "priceSpecification": {"@type": "PriceSpecification", "minPrice": min(nums), "maxPrice": max(nums), "priceCurrency": "BRL"}}
    return {"@type": "Offer", "price": nums[0], "priceCurrency": "BRL"}


def linha_preco(servico, preco):
    if len(servico) <= 24 and len(preco) <= 22:
        return (f'<p class="linha"><span class="nome">{esc(servico)}</span><span class="pont" aria-hidden="true"></span>'
                f'<span class="preco">{preco_html(preco)}</span></p>')
    return f'<p class="nome">{esc(servico)}</p><p class="preco-longo">{esc(preco)}</p>'


def preco_html(txt):
    m = re.match(r"^(a partir de|cada)\s+(.*)$", txt.strip(), re.I)
    return f"<small>{esc(m.group(1).lower())}</small>{esc(m.group(2))}" if m else esc(txt)


# ───────────────────────── partes comuns (vêm do index.html) ─────────────────────────
def trecho(home, nome):
    m = re.search(r"<!-- comum:%s:inicio[^>]*-->\n?(.*?)\n?<!-- comum:%s:fim -->" % (nome, nome), home, re.S)
    if not m:
        sys.exit(f"index.html sem a marca <!-- comum:{nome}:inicio --> ... <!-- comum:{nome}:fim -->")
    return m.group(1).strip("\n")


def adapta(fr, origem):
    fr = fr.replace('href="#inicio"', 'href="/"')
    fr = re.sub(r'href="#([\w-]+)"', r'href="/#\1"', fr)
    return re.sub(r'data-orig="([\w-]+)"', lambda m: f'data-orig="{origem}-{m.group(1)}"', fr)


def versao(caminho):
    return hashlib.sha1(open(caminho, "rb").read()).hexdigest()[:10]


class Layout:
    def __init__(self, site, home):
        self.home = home
        self.pixel = trecho(home, "pixel")
        self.topo, self.rodape, self.priv = trecho(home, "topo"), trecho(home, "rodape"), trecho(home, "priv")
        self.v_css = versao(os.path.join(site, "assets", "visage.css"))
        self.v_js = versao(os.path.join(site, "assets", "site.js"))

    def pagina(self, *, titulo, descricao, url, origem, corpo, ld, og_tipo="website", og_img=None, og_alt=None,
               extra_head="", noindex=False, blog_atual=False):
        og_img = og_img or (DOMINIO + "/img/og.jpg", 1200, 630)
        og_alt = og_alt or "O salão da Visage Concept em atendimento, sob as linhas de luz do teto."
        topo = adapta(self.topo, origem)
        if blog_atual:
            topo = topo.replace('<a href="/blog/">Blog</a>', '<a href="/blog/" aria-current="page">Blog</a>')
        return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(descricao)}">
{'<meta name="robots" content="noindex">' + chr(10) if noindex else ''}<link rel="canonical" href="{url}">
<meta name="theme-color" content="#13100D">
{MARCA_GERADOR}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Diário Visage" href="/blog/feed.xml">
<meta property="og:type" content="{og_tipo}">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="Visage Concept">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(descricao)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img[0]}">
<meta property="og:image:width" content="{og_img[1]}">
<meta property="og:image:height" content="{og_img[2]}">
<meta property="og:image:alt" content="{esc(og_alt)}">
{extra_head}<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="/assets/fontes/cormorant-garamond.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fontes/jost.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/visage.css?v={self.v_css}">
{self.pixel}
<script src="/assets/site.js?v={self.v_js}" defer></script>
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=1)}
</script>
</head>
<body>

{topo}

<main id="conteudo">
{corpo}
</main>

{adapta(self.rodape, origem)}

{self.priv}

</body>
</html>
"""


def chamada(origem):
    return f"""<aside class="chamada escuro sec" aria-labelledby="ch-t">
  <span class="arco-fio" aria-hidden="true"></span>
  <div class="wrap chamada-in">
    <p class="sobre">Visite</p>
    <h2 id="ch-t">Decidir o que a sua imagem diz começa por uma <em>conversa</em>.</h2>
    <p class="lede">A Visage recebe você com muito mais atenção. Pelo WhatsApp, a nossa equipe explica serviços, valores e horários, e marca com o profissional que você escolher.</p>
    <a class="bt bt-claro" href="/#visite" data-zap="geral" data-orig="{esc(origem)}">Fale com a gente</a>
    <p class="onde">Portugal Center, loja 16 · Lagoa Nova, Natal/RN</p>
  </div>
</aside>"""


def trilha_html(passos):
    lis = []
    for nome, url in passos:
        lis.append(f'<li><a href="{url}">{esc(nome)}</a></li>' if url else f'<li><span aria-current="page">{esc(nome)}</span></li>')
    return f'<nav class="trilha" aria-label="Trilha de navegação"><ol>{"".join(lis)}</ol></nav>'


def trilha_ld(passos, url_atual):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": k + 1, "name": nome, "item": DOMINIO + url if url else url_atual}
        for k, (nome, url) in enumerate(passos)]}


def capa_html(passos, sobre, h1, depois="", foto=""):
    if foto:   # capa com foto: o texto à esquerda e a foto num arco, como as aberturas da fachada
        return f"""<header class="capa escuro com-foto">
  <div class="leds" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="wrap capa-in">
    <div class="capa-txt">
    {trilha_html(passos)}
    <p class="sobre">{esc(sobre)}</p>
    <h1>{h1}</h1>
{depois}    </div>
    {foto}
  </div>
</header>"""
    return f"""<header class="capa escuro">
  <span class="arco-fio" aria-hidden="true"></span>
  <div class="leds" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="wrap capa-in">
    {trilha_html(passos)}
    <p class="sobre">{esc(sobre)}</p>
    <h1>{h1}</h1>
{depois}  </div>
</header>"""


def cartao_texto(p, mostrar_grupo=True, fotos=None):
    """Cartão de um texto. Com `fotos` (as fotos do blog), ganha a miniatura da capa; sem, fica como no início."""
    cat = f'<span class="cat">{esc(p["cluster"])}</span>' if mostrar_grupo else ""
    mini = fotos.miniatura(p["slug"]) if fotos else ""
    classe = "artigo com-foto" if mini else "artigo"
    return (f'        <li class="{classe}"><article>{mini}{cat}<h3><a href="/blog/{p["slug"]}/">{esc(p["h1"])}</a></h3>'
            f'<p>{esc(p["descricao"])}</p><span class="breve">{p["minutos"]} min de leitura</span></article></li>')


# ───────────────────────── fotos do blog (ferramentas/fotos-blog.json + img/blog/, feitos pelo fotos_blog.py) ─────────────────────────
class FotosBlog:
    """Vínculo post → fotos. Foto que falta em img/blog/ vira aviso e o post segue sem ela (capa tipográfica)."""
    RECORTES = {"capa": (4 / 5, (360, 640, 800, 1080)), "texto": (3 / 2, (640, 1080, 1360))}
    SIZES_CAPA = "(min-width:1024px) 440px, (min-width:560px) 460px, calc(100vw - 40px)"
    SIZES_TEXTO = "(min-width:760px) 714px, calc(100vw - 40px)"    # .prosa: 68ch, 714px na tela grande
    SIZES_RETRATO = "(min-width:520px) 440px, calc(100vw - 40px)"
    SIZES_MINI = "(min-width:1024px) 128px, 92px"

    def __init__(self, site, arq):
        self.site, self.fotos, self.posts = site, {}, {}
        if os.path.isfile(arq):
            cfg = json.load(open(arq, encoding="utf-8"))
            self.fotos, self.posts = cfg.get("fotos", {}), cfg.get("posts", {})

    def _existe(self, nome, tipo, onde):
        if nome not in self.fotos:
            aviso(onde, f"foto {nome!r} não está em ferramentas/fotos-blog.json"); return False
        if not self.fotos[nome].get("alt", "").strip():
            aviso(onde, f"foto {nome!r} sem texto alternativo (alt); ficou de fora"); return False
        falta = [w for w in self.RECORTES[tipo][1] if not os.path.isfile(os.path.join(self.site, "img", "blog", f"{nome}-{tipo}-{w}.webp"))]
        if falta:
            aviso(onde, f"foto {nome!r} sem as versões {tipo} {falta} em img/blog/ (rode ferramentas/fotos_blog.py); ficou de fora")
            return False
        return True

    def capa(self, slug):
        nome = self.posts.get(slug, {}).get("capa")
        return nome if nome and self._existe(nome, "capa", slug) else None

    def img(self, nome, tipo, sizes, largura, extra):
        prop, larguras = self.RECORTES[tipo]
        srcset = ", ".join(f"/img/blog/{nome}-{tipo}-{w}.webp {w}w" for w in larguras)
        return (f'<img src="/img/blog/{nome}-{tipo}-{largura}.webp" srcset="{srcset}" sizes="{sizes}" '
                f'width="{largura}" height="{round(largura / prop)}" alt="{esc(self.fotos[nome]["alt"])}"{extra}>')

    def figura_capa(self, nome):
        return '<figure class="capa-foto">' + self.img(nome, "capa", self.SIZES_CAPA, 1080, ' fetchpriority="high"') + "</figure>"

    def preload_capa(self, nome):
        srcset = ", ".join(f"/img/blog/{nome}-capa-{w}.webp {w}w" for w in self.RECORTES["capa"][1])
        return (f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" '
                f'imagesizes="{self.SIZES_CAPA}" fetchpriority="high">\n')

    def miniatura(self, slug):
        nome = self.capa(slug)
        if not nome:
            return ""
        prop, _ = self.RECORTES["capa"]
        srcset = f"/img/blog/{nome}-capa-360.webp 360w, /img/blog/{nome}-capa-640.webp 640w"
        return (f'<img class="mini" src="/img/blog/{nome}-capa-360.webp" srcset="{srcset}" sizes="{self.SIZES_MINI}" '
                f'width="360" height="{round(360 / prop)}" alt="{esc(self.fotos[nome]["alt"])}" loading="lazy" decoding="async">')

    def no_texto(self, slug, corpo_html, arq):
        """Põe as fotos do texto no fim da seção pedida (antes do subtítulo H2 seguinte)."""
        h2 = [m.start() for m in re.finditer(r"<h2 id=", corpo_html)]
        figuras = []
        for k, t in enumerate(self.posts.get(slug, {}).get("texto", [])):
            nome, secao = t.get("foto"), t.get("secao", 2)
            retrato = t.get("formato") == "retrato"   # foto de pessoa: recorte 4:5, mais estreita que o texto
            tipo, sizes, classe = ("capa", self.SIZES_RETRATO, "foto-texto retrato") if retrato else ("texto", self.SIZES_TEXTO, "foto-texto")
            if not nome or not self._existe(nome, tipo, arq):
                continue
            if not isinstance(secao, int) or not 1 <= secao < len(h2):
                aviso(arq, f"foto {nome!r}: seção {secao!r} não existe (o texto tem {len(h2)} subtítulos); foi para o fim da seção 2")
                secao = min(2, max(len(h2) - 1, 0))
            leg = f'<figcaption>{esc(t["legenda"])}</figcaption>' if t.get("legenda") else ""
            fig = (f'<figure class="{classe}">' + self.img(nome, tipo, sizes, 1080, ' loading="lazy" decoding="async"')
                   + leg + "</figure>")
            figuras.append((h2[secao] if secao < len(h2) else len(corpo_html), k, fig))
        for pos, _, fig in sorted(figuras, reverse=True):
            corpo_html = corpo_html[:pos] + fig + "\n" + corpo_html[pos:]
        return corpo_html, len(figuras)

    def social(self, nome, destino):
        """Copia o recorte 16:9 da foto de capa para blog/<slug>/capa.jpg (a imagem das redes sociais)."""
        orig = os.path.join(self.site, "img", "blog", f"{nome}-social.jpg")
        if not os.path.isfile(orig):
            return False
        novo = open(orig, "rb").read()
        if not os.path.isfile(destino) or open(destino, "rb").read() != novo:
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino, "wb") as f:
                f.write(novo)
        return True


# ───────────────────────── capa para redes sociais (opcional: Pillow + fontTools) ─────────────────────────
def capa_social(site, destino, rotulo, titulo):
    try:
        from io import BytesIO
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
        from fontTools.ttLib import TTFont
    except Exception:
        return False
    def fonte(arq, tam, peso):
        f = TTFont(os.path.join(site, "assets", "fontes", arq)); f.flavor = None
        b = BytesIO(); f.save(b); b.seek(0)
        ft = ImageFont.truetype(b, tam)
        try: ft.set_variation_by_axes([peso])
        except Exception: pass
        return ft
    W, H = 1200, 675
    noite, claro, claro2, cobre = (19, 16, 13), (243, 238, 231), (190, 182, 172), (214, 165, 124)
    im = Image.new("RGB", (W, H), noite)
    brilho = Image.new("L", (W, H), 0); ImageDraw.Draw(brilho).ellipse((-260, -320, 760, 520), fill=46)
    im = Image.composite(Image.new("RGB", (W, H), (58, 46, 37)), im, brilho.filter(ImageFilter.GaussianBlur(160)))
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(camada)
    x0, x1, y0 = 840, 1150, 150; r = (x1 - x0) // 2
    dr.arc((x0, y0, x1, y0 + 2 * r), 180, 360, fill=(243, 238, 231, 46), width=2)
    dr.line((x0, y0 + r, x0, H), fill=(243, 238, 231, 46), width=2); dr.line((x1, y0 + r, x1, H), fill=(243, 238, 231, 46), width=2)
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(luz)
    for x in (1080, 1150, 1220):   # as três linhas de LED do teto, na mesma inclinação do site
        dl.line((x, -40, x - math.tan(math.radians(29)) * (H + 80), H + 40), fill=(255, 243, 226, 120), width=2)
    camada = Image.alpha_composite(camada, luz.filter(ImageFilter.GaussianBlur(5)))
    camada = Image.alpha_composite(camada, luz)
    im = Image.alpha_composite(im.convert("RGBA"), camada)
    d = ImageDraw.Draw(im)
    def espacado(x, y, txt, ft, cor, esp):
        for ch in txt:
            d.text((x, y), ch, font=ft, fill=cor); x += d.textlength(ch, font=ft) + esp
        return x
    # marca: VIS + V invertido + GE, como a placa da fachada
    fm, fc = fonte("cormorant-garamond.woff2", 34, 600), fonte("jost.woff2", 12, 500)
    x = espacado(80, 66, "VIS", fm, claro, 6)
    l, t, r, b = fm.getbbox("V")
    v = Image.new("RGBA", (r - l, b - t), (0, 0, 0, 0)); ImageDraw.Draw(v).text((-l, -t), "V", font=fm, fill=claro)
    im.alpha_composite(v.rotate(180), (int(x + l), 66 + t)); d = ImageDraw.Draw(im)
    x += d.textlength("V", font=fm) + 6
    espacado(x, 66, "GE", fm, claro, 6)
    espacado(96, 112, "CONCEPT", fc, claro, 8)
    fr = fonte("jost.woff2", 20, 500)
    espacado(80, 236, rotulo.upper(), fr, cobre, 6)
    for tam in (78, 70, 62, 56, 50):
        ft = fonte("cormorant-garamond.woff2", tam, 500)
        linhas, atual = [], ""
        for palavra in titulo.split():
            teste = (atual + " " + palavra).strip()
            if d.textlength(teste, font=ft) <= 720: atual = teste
            else: linhas.append(atual); atual = palavra
        linhas.append(atual)
        if len(linhas) <= 4: break
    y = 286
    for ln in linhas[:4]:
        d.text((78, y), ln, font=ft, fill=claro); y += int(tam * 1.06)
    espacado(80, H - 78, "VISAGECONCEPT.COM.BR  ·  LAGOA NOVA, NATAL", fonte("jost.woff2", 15, 400), claro2, 3.2)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im.convert("RGB").save(destino, "JPEG", quality=84, optimize=True, progressive=True)
    return True


# ───────────────────────── datas do sitemap ─────────────────────────
def data_git(site, rel, hoje):
    try:
        st = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=site, capture_output=True, text=True, timeout=20)
        if st.returncode != 0 or st.stdout.strip():
            return hoje
        lg = subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=site, capture_output=True, text=True, timeout=20)
        return dt.date.fromisoformat(lg.stdout.strip()) if lg.stdout.strip() else hoje
    except Exception:
        return hoje


def grava(caminho, conteudo):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(conteudo)


def gerado_por_nos(pasta):
    idx = os.path.join(pasta, "index.html")
    return os.path.isfile(idx) and MARCA_GERADOR in open(idx, encoding="utf-8", errors="ignore").read(4000)


# ───────────────────────── principal ─────────────────────────
def main():
    raiz_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--conteudo", required=True, help="pasta com posts/ e paginas/")
    ap.add_argument("--site", default=raiz_repo, help="pasta do site (padrão: este repositório)")
    ap.add_argument("--hoje", default=None, help="AAAA-MM-DD (padrão: hoje)")
    a = ap.parse_args()
    site, hoje = os.path.abspath(a.site), (dt.date.fromisoformat(a.hoje) if a.hoje else dt.date.today())
    home_arq = os.path.join(site, "index.html")
    home = open(home_arq, encoding="utf-8").read()
    lay = Layout(site, home)
    carta = carta_da_home(home)
    fotos = FotosBlog(site, os.path.join(os.path.dirname(os.path.abspath(__file__)), "fotos-blog.json"))

    posts = le_pasta(os.path.join(a.conteudo, "posts"), "post")
    paginas = le_pasta(os.path.join(a.conteudo, "paginas"), "pagina")
    futuros = [p for p in posts + paginas if p["pub"] > hoje]
    for p in futuros:
        print(f"agendado  {p['arquivo']}: sai em {p['pub'].isoformat()}, fica de fora por enquanto")
    posts = [p for p in posts if p["pub"] <= hoje]
    paginas = [p for p in paginas if p["pub"] <= hoje]
    vistos = {}
    for p in posts + paginas:
        if p["slug"] in vistos:
            erro(p["arquivo"], f"slug repetido (também em {vistos[p['slug']]})")
        vistos[p["slug"]] = p["arquivo"]
    for p in paginas:
        if p["slug"] in RESERVADOS:
            erro(p["arquivo"], f"o slug {p['slug']!r} é reservado pelo site")
        servico = carta.get(norm(p["servico"]))
        if servico:
            if norm(servico[1]) != norm(p["preco_texto"]):
                erro(p["arquivo"], f"preço diferente da carta do site: carta diz {servico[1]!r}, a página diz {p['preco_texto']!r}")
        else:
            achou = confere_precos(p, carta)
            if not achou:
                aviso(p["arquivo"], f"serviço {p['servico']!r} não está na carta do site: confira o preço {p['preco_texto']!r} com a Visage")
    for p in posts + paginas:
        confere_corpo(p, carta)
    slugs_posts = {p["slug"] for p in posts}
    slugs_paginas = {p["slug"] for p in paginas}
    agendados = {p["slug"] for p in futuros}
    for s in fotos.posts:
        if s not in slugs_posts and s not in agendados:
            aviso("fotos-blog.json", f"fotos ligadas a um texto que não existe: {s!r}")

    # converte o Markdown (também acha o H1 e os H2 de cada texto)
    for p in posts + paginas:
        ctx = Contexto(p["arquivo"], ("blog-" if p["tipo_item"] == "post" else "") + p["slug"], slugs_posts, slugs_paginas)
        p["html"] = markdown(p["corpo"], ctx)
        p["h1"] = texto_puro(inline(ctx.h1, ctx)) if ctx.h1 else p["titulo_seo"]
        if not ctx.h1:
            aviso(p["arquivo"], "sem título H1 (# ...); usei o titulo_seo")
        p["h1_html"] = inline(ctx.h1, ctx) if ctx.h1 else esc(p["titulo_seo"])
        p["h2"] = ctx.h2
        palavras = len(texto_puro(p["html"]).split())
        p["palavras"], p["minutos"] = palavras, max(1, math.ceil(palavras / 200))
        palavras_h1 = set(re.findall(r"[a-z0-9]+", norm(p["h1"])))
        faltam = [w for w in re.findall(r"[a-z0-9]+", norm(p["palavra_chave"])) if w not in LIGACAO and w not in palavras_h1]
        if faltam:
            aviso(p["arquivo"], f"palavra(s) da palavra-chave fora do H1: {', '.join(faltam)}")
    if erros:
        print("\n".join(avisos + erros)); print(f"\n{len(erros)} erro(s): nada foi gravado."); sys.exit(1)

    # grupos
    grupos = {}
    for p in sorted(posts, key=lambda p: (p["pub"], p["atu"], p["slug"]), reverse=True):
        grupos.setdefault(p["cluster"], []).append(p)
    pag_grupo = {}
    for g, lista in grupos.items():
        gs = slugify(g)
        if len(lista) >= MIN_GRUPO_PAGINA:
            if gs in slugs_posts or gs == "feed":
                aviso(g, f"grupo sem página própria: o endereço /blog/{gs}/ já é de um texto")
            else:
                pag_grupo[g] = gs
    def trilha_post(p):
        t = [("Início", "/"), ("Diário", "/blog/")]
        if p["cluster"] in pag_grupo: t.append((p["cluster"], f"/blog/{pag_grupo[p['cluster']]}/"))
        return t + [(p["h1"], None)]

    gerados, mapa_site = [], []
    # ── textos ──
    for p in posts:
        url = f"{DOMINIO}/blog/{p['slug']}/"
        capa_arq = os.path.join(site, "blog", p["slug"], "capa.jpg")
        foto_capa = fotos.capa(p["slug"])
        og_alt = fotos.fotos[foto_capa]["alt"] if foto_capa else p["imagem_capa_alt"]
        if foto_capa and fotos.social(foto_capa, capa_arq):       # recorte da foto de capa
            og = (url + "capa.jpg", 1200, 675)
        elif capa_social(site, capa_arq, p["cluster"], p["h1"]) or os.path.isfile(capa_arq):   # capa tipográfica
            og = (url + "capa.jpg", 1200, 675)
            og_alt = p["imagem_capa_alt"]
        else:
            og = (DOMINIO + "/img/og.jpg", 1200, 630)
            og_alt = p["imagem_capa_alt"]
        trilha = trilha_post(p)
        meta = [f'<span>Por {esc(p["autor"])}</span>', f'<span><time datetime="{p["pub"].isoformat()}">{data_br(p["pub"])}</time></span>']
        if p["atu"] > p["pub"]:
            meta.append(f'<span>Atualizado em <time datetime="{p["atu"].isoformat()}">{data_br(p["atu"])}</time></span>')
        meta.append(f'<span>{p["minutos"]} min de leitura</span>')
        capa = capa_html(trilha, p["cluster"], p["h1_html"], f'    <p class="meta">{" ".join(meta)}</p>\n',
                         foto=fotos.figura_capa(foto_capa) if foto_capa else "")
        texto_html, _ = fotos.no_texto(p["slug"], p["html"], p["arquivo"])
        sumario = ""
        if p["tipo"] == "pilar" and len(p["h2"]) >= 3:
            sumario = ('<nav class="sumario" aria-labelledby="sum-t"><p class="sobre" id="sum-t">Neste texto</p><ol>'
                       + "".join(f'<li><a href="#{a_}">{esc(t)}</a></li>' for a_, t in p["h2"]) + "</ol></nav>")
        irmaos = [q for q in grupos[p["cluster"]] if q is not p]
        irmaos.sort(key=lambda q: (q["tipo"] != "pilar", -q["pub"].toordinal()))
        rel = irmaos[:3] or [q for q in sorted(posts, key=lambda q: q["pub"], reverse=True) if q is not p][:3]
        pilar = next((q for q in irmaos if q["tipo"] == "pilar"), None) if p["tipo"] != "pilar" else None
        relacionados = ""
        if rel:
            guia = f'<p class="pilar">Comece pelo guia: <a href="/blog/{pilar["slug"]}/">{esc(pilar["h1"])}</a></p>' if pilar else ""
            relacionados = f"""<section class="relacionados sec" aria-labelledby="rel-t">
  <div class="wrap">
    <h2 id="rel-t">Continue <em>lendo</em>.</h2>
    {guia}
    <ul class="artigos">
{chr(10).join(cartao_texto(q) for q in rel)}
    </ul>
  </div>
</section>"""
        corpo = f"""<article class="post">
{capa}
<div class="corpo">
  <div class="wrap post-grade{' com-sumario' if sumario else ''}">
    {sumario}
    <div class="prosa">
{texto_html}
    </div>
  </div>
</div>
</article>
{chamada("blog-" + p["slug"])}
{relacionados}"""
        autor = ({"@type": "Organization", "@id": ID_BARBEARIA, "name": "Visage Concept"} if "visage" in p["autor"].lower()
                 else {"@type": "Person", "name": p["autor"]})
        sec = p.get("secundarias") or []
        palavras_chave = [p["palavra_chave"]] + ([sec] if isinstance(sec, str) else [x for x in sec if isinstance(x, str)])
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "BlogPosting", "@id": url + "#texto", "headline": p["h1"][:110], "description": p["descricao"],
             "datePublished": p["pub"].isoformat(), "dateModified": p["atu"].isoformat(), "inLanguage": "pt-BR",
             "author": autor,
             "publisher": {"@type": "BarberShop", "@id": ID_BARBEARIA, "name": "Visage Concept", "url": DOMINIO + "/",
                           "logo": {"@type": "ImageObject", "url": DOMINIO + "/apple-touch-icon.png", "width": 180, "height": 180}},
             "image": [{"@type": "ImageObject", "url": og[0], "width": og[1], "height": og[2]}] + (
                 [{"@type": "ImageObject", "url": f"{DOMINIO}/img/blog/{foto_capa}-capa-1080.webp", "width": 1080, "height": 1350}]
                 if foto_capa else []),
             "mainEntityOfPage": {"@type": "WebPage", "@id": url}, "url": url,
             "articleSection": p["cluster"], "keywords": ", ".join(palavras_chave), "wordCount": p["palavras"]},
            trilha_ld(trilha, url)]}
        extra = (f'<meta property="article:published_time" content="{p["pub"].isoformat()}">\n'
                 f'<meta property="article:modified_time" content="{p["atu"].isoformat()}">\n'
                 f'<meta property="article:section" content="{esc(p["cluster"])}">\n'
                 + (fotos.preload_capa(foto_capa) if foto_capa else ""))
        grava(os.path.join(site, "blog", p["slug"], "index.html"),
              lay.pagina(titulo=p["titulo_seo"], descricao=p["descricao"], url=url, origem="blog-" + p["slug"], corpo=corpo, ld=ld,
                         og_tipo="article", og_img=og, og_alt=og_alt, extra_head=extra))
        gerados.append(f"blog/{p['slug']}/index.html"); mapa_site.append((url, p["atu"]))

    # ── páginas de serviço ──
    for p in paginas:
        url = f"{DOMINIO}/{p['slug']}/"
        capa_arq = os.path.join(site, p["slug"], "capa.jpg")
        if capa_social(site, capa_arq, "Serviço", p["h1"]) or os.path.isfile(capa_arq):
            og = (url + "capa.jpg", 1200, 675)
        else:
            og = (DOMINIO + "/img/og.jpg", 1200, 630)
        orig = p["slug"]
        trilha = [("Início", "/"), (p["h1"], None)]
        curto = len(p["servico"]) + len(p["preco_texto"]) <= 44
        chip = f'      <p class="preco-chip">{esc(p["servico"])} · <b>{esc(p["preco_texto"])}</b></p>\n' if curto else ""
        acoes = f"""    <div class="acoes">
      <a class="bt bt-claro" href="/#visite" data-zap="geral" data-orig="{orig}-capa">Marcar o meu horário</a>
{chip}    </div>
"""
        capa = capa_html(trilha, "Serviço · Lagoa Nova, Natal", p["h1_html"], acoes)
        corpo = f"""{capa}
<div class="corpo">
  <div class="wrap servico-grade">
    <div class="prosa">
{p["html"]}
    </div>
    <aside class="lado" aria-label="Preço e endereço">
      <div class="cartao">
        <p class="sobre">Preço</p>
        {linha_preco(p["servico"], p["preco_texto"])}
      </div>
      <div class="cartao">
        <p class="sobre">Endereço</p>
        <address>{ENDERECO_HTML}</address>
        <a class="bt-link" href="{MAPA}" target="_blank" rel="noopener" data-rota="{orig}">Como chegar</a>
        <a class="bt bt-escuro" href="/#visite" data-zap="geral" data-orig="{orig}-lado">Marcar o meu horário</a>
      </div>
    </aside>
  </div>
</div>
{chamada(orig)}"""
        servico = {"@type": "Service", "@id": url + "#servico", "name": p["servico"], "serviceType": p["servico"],
                   "description": p["descricao"], "url": url,
                   "provider": {"@type": "BarberShop", "@id": ID_BARBEARIA, "name": "Visage Concept", "url": DOMINIO + "/"},
                   "areaServed": {"@type": "City", "name": "Natal"}}
        oferta = preco_ld(p["preco_texto"])
        if oferta:
            oferta["url"] = url; servico["offers"] = oferta
        ld = {"@context": "https://schema.org", "@graph": [servico, trilha_ld(trilha, url)]}
        grava(os.path.join(site, p["slug"], "index.html"),
              lay.pagina(titulo=p["titulo_seo"], descricao=p["descricao"], url=url, origem=orig, corpo=corpo, ld=ld,
                         og_img=og, og_alt=p["imagem_capa_alt"]))
        gerados.append(f"{p['slug']}/index.html"); mapa_site.append((url, p["atu"]))

    # ── Diário (índice) e páginas de grupo ──
    por_data = sorted(posts, key=lambda p: (p["pub"], p["atu"]), reverse=True)
    url_blog = DOMINIO + "/blog/"
    abre_blog = capa_html([("Início", "/"), ("Diário", None)], "Diário Visage", "Visagismo, sem <em>mistério</em>.",
                          '    <p class="lede">Leituras curtas para você entender a sua imagem antes de sentar na cadeira.</p>\n')
    em_breve = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos", "diario-em-breve.html"), encoding="utf-8").read().rstrip()
    if posts:
        secoes = []
        if len(posts) > POR_PAGINA_INICIO:
            secoes.append(f"""<section class="grupo-lista sec" aria-labelledby="g-recentes">
  <div class="wrap">
    <h2 id="g-recentes">Mais recentes</h2>
    <ul class="artigos">
{chr(10).join(cartao_texto(p, True, fotos) for p in por_data[:POR_PAGINA_INICIO])}
    </ul>
  </div>
</section>""")
        for g, lista in sorted(grupos.items(), key=lambda kv: kv[1][0]["pub"], reverse=True):
            gs = slugify(g)
            todos = (f'<a class="bt-link" href="/blog/{pag_grupo[g]}/">Todos os textos de {esc(g)}</a>' if g in pag_grupo else "")
            ordem = sorted(lista, key=lambda q: (q["tipo"] != "pilar", -q["pub"].toordinal()))
            secoes.append(f"""<section class="grupo-lista sec" id="g-{gs}" aria-labelledby="g-{gs}-t">
  <div class="wrap">
    <div class="grupo-cab"><h2 id="g-{gs}-t">{esc(g)}</h2>{todos}</div>
    <ul class="artigos">
{chr(10).join(cartao_texto(q, False, fotos) for q in ordem)}
    </ul>
  </div>
</section>""")
        corpo_blog = abre_blog + "\n" + "\n".join(secoes) + "\n" + chamada("blog")
    else:
        corpo_blog = abre_blog + f"""
<section class="grupo-lista sec" aria-labelledby="g-breve">
  <div class="wrap">
    <h2 id="g-breve">Em <em>breve</em></h2>
{em_breve}
  </div>
</section>
""" + chamada("blog")
    ld_blog = {"@context": "https://schema.org", "@graph": [
        {"@type": "Blog", "@id": url_blog + "#blog", "name": "Diário Visage", "url": url_blog, "inLanguage": "pt-BR",
         "description": "Leituras curtas para você entender a sua imagem antes de sentar na cadeira.",
         "publisher": {"@type": "BarberShop", "@id": ID_BARBEARIA, "name": "Visage Concept", "url": DOMINIO + "/"},
         "blogPost": [{"@type": "BlogPosting", "headline": p["h1"][:110], "url": f"{DOMINIO}/blog/{p['slug']}/",
                       "datePublished": p["pub"].isoformat()} for p in por_data[:20]]},
        trilha_ld([("Início", "/"), ("Diário", None)], url_blog)]}
    grava(os.path.join(site, "blog", "index.html"),
          lay.pagina(titulo="Blog de visagismo e cuidado masculino · Diário Visage",
                     descricao="Leituras curtas da Visage Concept, em Natal, sobre visagismo, corte e barba, para você entender a sua imagem antes de sentar na cadeira.",
                     url=url_blog, origem="blog", corpo=corpo_blog, ld=ld_blog, noindex=not posts, blog_atual=True))
    gerados.append("blog/index.html")
    if posts:
        mapa_site.append((url_blog, max(p["atu"] for p in posts)))
    for g, gs in pag_grupo.items():
        lista = grupos[g]; url_g = f"{url_blog}{gs}/"
        trilha = [("Início", "/"), ("Diário", "/blog/"), (g, None)]
        corpo_g = capa_html(trilha, "Diário Visage", esc(g),
                            '    <p class="lede">Todos os textos do Diário sobre este tema, do mais recente ao mais antigo.</p>\n') + f"""
<section class="grupo-lista sec" aria-labelledby="g-lista">
  <div class="wrap">
    <h2 class="sr" id="g-lista">Textos sobre {esc(g)}</h2>
    <ul class="artigos">
{chr(10).join(cartao_texto(q, False, fotos) for q in lista)}
    </ul>
  </div>
</section>
""" + chamada("blog-" + gs)
        ld_g = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": url_g, "name": f"{g} · Diário Visage", "url": url_g, "inLanguage": "pt-BR",
             "isPartOf": {"@id": url_blog + "#blog"}}, trilha_ld(trilha, url_g)]}
        grava(os.path.join(site, "blog", gs, "index.html"),
              lay.pagina(titulo=f"{g} · Diário Visage", url=url_g, origem="blog-" + gs, corpo=corpo_g, ld=ld_g, blog_atual=True,
                         descricao=f"Textos do Diário Visage sobre {g}, da Visage Concept, barbearia e visagismo em Lagoa Nova, Natal."))
        gerados.append(f"blog/{gs}/index.html"); mapa_site.append((url_g, max(q["atu"] for q in lista)))

    # ── RSS ──
    def rfc822(d):
        return format_datetime(dt.datetime(d.year, d.month, d.day, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-3))))
    itens = "".join(f"""
    <item>
      <title>{esc(p["h1"])}</title>
      <link>{DOMINIO}/blog/{p["slug"]}/</link>
      <guid isPermaLink="true">{DOMINIO}/blog/{p["slug"]}/</guid>
      <pubDate>{rfc822(p["pub"])}</pubDate>
      <category>{esc(p["cluster"])}</category>
      <description>{esc(p["descricao"])}</description>
    </item>""" for p in por_data[:30])
    ultima = rfc822(max([p["atu"] for p in posts], default=hoje))
    grava(os.path.join(site, "blog", "feed.xml"), f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Diário Visage</title>
    <link>{url_blog}</link>
    <atom:link href="{url_blog}feed.xml" rel="self" type="application/rss+xml"/>
    <description>Leituras curtas da Visage Concept sobre visagismo, corte e barba.</description>
    <language>pt-BR</language>
    <lastBuildDate>{ultima}</lastBuildDate>{itens}
  </channel>
</rss>
""")
    gerados.append("blog/feed.xml")

    # ── Diário na página inicial ──
    if posts:
        regiao = ("      <ul class=\"artigos\">\n" + "\n".join(cartao_texto(p) for p in por_data[:POR_PAGINA_INICIO])
                  + "\n      </ul>\n      <p class=\"diario-pe\"><a class=\"bt-link\" href=\"/blog/\">Ler todos os textos do Diário</a></p>")
    else:
        regiao = em_breve
    nova = re.sub(r"(<!-- diario:inicio[^>]*-->\n)(.*?)(\n\s*<!-- diario:fim -->)", lambda m: m.group(1) + regiao + m.group(3), home, count=1, flags=re.S)
    nova = re.sub(r"assets/site\.js\?v=[0-9a-f]+", f"assets/site.js?v={lay.v_js}", nova)
    if nova != home:
        grava(home_arq, nova)
    p404 = os.path.join(site, "404.html")
    if os.path.isfile(p404):
        t = open(p404, encoding="utf-8").read()
        t2 = re.sub(r"assets/site\.js\?v=[0-9a-f]+", f"assets/site.js?v={lay.v_js}", t)
        for nome in ("pixel", "priv"):   # a 404 usa o mesmo pixel e a mesma janela de privacidade do início
            bloco = re.search(r"<!-- comum:%s:inicio.*?<!-- comum:%s:fim -->" % (nome, nome), nova, re.S).group(0)
            t2 = re.sub(r"<!-- comum:%s:inicio.*?<!-- comum:%s:fim -->" % (nome, nome), lambda m: bloco, t2, count=1, flags=re.S)
        if t2 != t: grava(p404, t2)

    # ── limpeza: tira páginas geradas antes que não existem mais ──
    validos_blog = slugs_posts | set(pag_grupo.values())
    pasta_blog = os.path.join(site, "blog")
    for nome in os.listdir(pasta_blog):
        cam = os.path.join(pasta_blog, nome)
        if os.path.isdir(cam) and nome not in validos_blog and gerado_por_nos(cam):
            shutil.rmtree(cam); print(f"apagado   blog/{nome}/ (texto ou grupo que saiu)")
    for nome in os.listdir(site):
        cam = os.path.join(site, nome)
        if os.path.isdir(cam) and nome not in slugs_paginas and nome not in RESERVADOS and not nome.startswith(".") and gerado_por_nos(cam):
            shutil.rmtree(cam); print(f"apagado   {nome}/ (página de serviço que saiu)")

    # ── sitemap e robots ──
    mapa_site.insert(0, (DOMINIO + "/", data_git(site, "index.html", hoje)))
    urls = "".join(f"\n  <url>\n    <loc>{u}</loc>\n    <lastmod>{d.isoformat()}</lastmod>\n  </url>" for u, d in mapa_site)
    grava(os.path.join(site, "sitemap.xml"), f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}\n</urlset>\n')
    grava(os.path.join(site, "robots.txt"), f"User-agent: *\nAllow: /\n\nSitemap: {DOMINIO}/sitemap.xml\n")

    print("\n".join(avisos))
    print(f"\nok: {len(posts)} texto(s), {len(paginas)} página(s) de serviço, {len(pag_grupo)} página(s) de grupo, "
          f"{len(mapa_site)} URL(s) no sitemap.")
    for g in gerados:
        print("  " + g)


if __name__ == "__main__":
    main()
