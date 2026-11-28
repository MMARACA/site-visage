#!/usr/bin/env python3
"""Avisa o IndexNow (Bing, Yandex, Seznam, Naver e outros) de páginas novas ou alteradas do visageconcept.com.br.

Por padrão só SIMULA: mostra o que seria enviado e não manda nada. Para enviar de verdade, acrescente --enviar.
Rode depois de publicar (push no GitHub e o site no ar), nunca antes: o buscador visita as URLs na hora.

Exemplos, na pasta do repositório:
    python ferramentas/indexnow.py https://visageconcept.com.br/blog/meu-texto/        # simula uma URL
    python ferramentas/indexnow.py --sitemap --desde 2026-12-01                         # simula as do sitemap alteradas desde a data
    python ferramentas/indexnow.py --sitemap --desde 2026-12-01 --enviar                # envia

A chave fica no arquivo <chave>.txt na raiz do site (https://visageconcept.com.br/<chave>.txt). Ela é pública por
desenho do IndexNow: só prova que quem avisa é dono do domínio. Só biblioteca padrão.
"""
import argparse, glob, json, os, re, sys, urllib.error, urllib.request
import xml.etree.ElementTree as ET

HOST = "visageconcept.com.br"
DOMINIO = "https://" + HOST
ENDPOINT = "https://api.indexnow.org/indexnow"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESPOSTAS = {200: "recebido", 202: "recebido; a chave ainda será conferida", 400: "pedido mal formado",
             403: "chave não aceita (o arquivo da chave está no ar?)", 422: "alguma URL não é do domínio ou não bate com a chave",
             429: "muitos pedidos; espere e tente de novo"}


def chave():
    achadas = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(RAIZ, "*.txt"))
               if re.fullmatch(r"[0-9a-f]{32}", os.path.basename(p)[:-4])]
    if len(achadas) != 1:
        sys.exit(f"esperava exatamente um arquivo <chave>.txt na raiz do site; achei {len(achadas)}")
    k = achadas[0]
    if open(os.path.join(RAIZ, k + ".txt"), encoding="utf-8").read().strip() != k:
        sys.exit(f"o arquivo {k}.txt tem de conter só a própria chave")
    return k


def do_sitemap(desde):
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = []
    for u in ET.parse(os.path.join(RAIZ, "sitemap.xml")).getroot().findall("s:url", ns):
        loc, mod = u.findtext("s:loc", "", ns).strip(), u.findtext("s:lastmod", "", ns).strip()
        if not desde or (mod and mod[:10] >= desde):
            urls.append(loc)
    return urls


def main():
    ap = argparse.ArgumentParser(description="Avisa o IndexNow de URLs novas ou alteradas (simula por padrão).")
    ap.add_argument("urls", nargs="*", help="URLs completas do site")
    ap.add_argument("--sitemap", action="store_true", help="usa as URLs do sitemap.xml")
    ap.add_argument("--desde", help="com --sitemap: só as URLs com lastmod igual ou depois de AAAA-MM-DD")
    ap.add_argument("--enviar", action="store_true", help="envia de verdade (sem isto, só simula)")
    a = ap.parse_args()
    urls = list(a.urls) + (do_sitemap(a.desde) if a.sitemap else [])
    urls = list(dict.fromkeys(urls))
    fora = [u for u in urls if not u.startswith(DOMINIO + "/")]
    if fora:
        sys.exit("URLs fora do domínio: " + ", ".join(fora))
    if not urls:
        sys.exit("nenhuma URL para avisar")
    if len(urls) > 10000:
        sys.exit("o IndexNow aceita até 10.000 URLs por pedido")
    k = chave()
    corpo = {"host": HOST, "key": k, "keyLocation": f"{DOMINIO}/{k}.txt", "urlList": urls}
    print(json.dumps(corpo, ensure_ascii=False, indent=2))
    if not a.enviar:
        print(f"\nSIMULAÇÃO: {len(urls)} URL(s), nada foi enviado. Acrescente --enviar para mandar a {ENDPOINT}.")
        return
    req = urllib.request.Request(ENDPOINT, data=json.dumps(corpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            st = r.status
    except urllib.error.HTTPError as e:
        st = e.code
    except urllib.error.URLError as e:
        sys.exit(f"falha de rede: {e.reason}")
    print(f"\nIndexNow respondeu {st}: {RESPOSTAS.get(st, 'resposta inesperada')}")
    sys.exit(0 if st in (200, 202) else 1)


if __name__ == "__main__":
    main()
