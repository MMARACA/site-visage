#!/usr/bin/env python3
"""Fotos do blog da Visage Concept: gera as versões otimizadas a partir das fotos originais.

Uso, na pasta do repositório:
    python ferramentas/fotos_blog.py --origem "C:\\Users\\Matbu\\Downloads\\visage-fotos-blog-2026-11-30\\orig"

Opções:
    --forcar           refaz todos os arquivos, mesmo os que já existem
    --previa <pasta>   em vez de gravar no site, monta folhas JPG com os recortes (para conferir o foco)
    --limpar           apaga de img/blog/ os arquivos que não saem mais do fotos-blog.json

Entrada: ferramentas/fotos-blog.json (fotos, foco do recorte, texto alternativo e o vínculo com cada post).
Saída, em img/blog/ (só estes arquivos vão para o git; os originais ficam fora):
    <nome>-capa-<360|640|800|1080>.webp    recorte 4:5, para a capa do post, a miniatura dos cartões e a foto
                                        do texto marcada com "formato": "retrato"
    <nome>-texto-<640|1080|1360>.webp   recorte 3:2, para as fotos no meio do texto
    <nome>-social.jpg                   recorte 16:9 em 1200x675, que o gerador copia para blog/<slug>/capa.jpg
Cada foto ganha só os recortes de que precisa (capa de algum post, foto do texto de algum post ou as duas).
Precisa do Pillow (pip install pillow). Depois de rodar, gere o blog de novo com ferramentas/gerar.py.
"""
import argparse, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CONFIG = os.path.join(AQUI, "fotos-blog.json")
# formato: (proporção largura/altura, larguras, qualidade WebP)
RECORTES = {
    "capa": (4 / 5, (360, 640, 800, 1080), 80),
    "texto": (3 / 2, (640, 1080, 1360), 80),
}
SOCIAL = (1200, 675)


def le_config():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def usos(cfg):
    """Quais recortes cada foto precisa, olhando o vínculo dos posts."""
    u = {}
    for slug, p in cfg["posts"].items():
        if p.get("capa"):
            u.setdefault(p["capa"], set()).update({"capa", "social"})
        for t in p.get("texto", []):   # "formato": "retrato" usa o recorte 4:5 da capa, em tamanho menor
            u.setdefault(t["foto"], set()).add("capa" if t.get("formato") == "retrato" else "texto")
    return u


def recorte(im, proporcao, foco):
    """Corta na proporção pedida, com o centro do corte no ponto de foco (x, y de 0 a 1)."""
    W, H = im.size
    fx, fy = foco
    if W / H > proporcao:                     # imagem mais larga que o recorte: corta dos lados
        w, h = round(H * proporcao), H
    else:                                     # mais alta: corta em cima e embaixo
        w, h = W, round(W / proporcao)
    x = min(max(round(fx * W - w / 2), 0), W - w)
    y = min(max(round(fy * H - h / 2), 0), H - h)
    return im.crop((x, y, x + w, y + h))


def foco_de(foto, tipo):
    f = foto.get("foco", {})
    v = f.get(tipo, f.get("padrao", 0.5)) if isinstance(f, dict) else f
    return tuple(v) if isinstance(v, list) else (0.5, float(v))


def abre(origem, foto):
    from PIL import Image, ImageOps
    caminho = os.path.join(origem, foto["arquivo"])
    if not os.path.isfile(caminho):
        sys.exit(f"original não encontrado: {caminho}")
    return ImageOps.exif_transpose(Image.open(caminho)).convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--origem", help="pasta com os originais (padrão: origem_padrao do JSON)")
    ap.add_argument("--forcar", action="store_true")
    ap.add_argument("--previa", help="pasta onde montar as folhas de conferência dos recortes")
    ap.add_argument("--limpar", action="store_true")
    a = ap.parse_args()
    try:
        from PIL import Image, ImageDraw
    except Exception:
        sys.exit("precisa do Pillow: pip install pillow")
    cfg = le_config()
    origem = a.origem or cfg.get("origem_padrao", "")
    fotos, precisa = cfg["fotos"], usos(cfg)
    faltam = sorted(n for n in precisa if n not in fotos)
    if faltam:
        sys.exit("posts citam fotos que não estão em 'fotos': " + ", ".join(faltam))
    destino = os.path.join(RAIZ, "img", "blog")

    if a.previa:
        os.makedirs(a.previa, exist_ok=True)
        for tipo, prop in (("capa", 4 / 5), ("texto", 3 / 2), ("social", 16 / 9)):
            nomes = [n for n in fotos if (tipo in precisa.get(n, ()))]
            alt = 300
            cel = [(n, recorte(abre(origem, fotos[n]), prop, foco_de(fotos[n], tipo))) for n in nomes]
            larg = round(alt * prop)
            cols = max(1, 1800 // (larg + 10))
            folha = Image.new("RGB", (cols * (larg + 10) + 10, ((len(cel) + cols - 1) // cols) * (alt + 34) + 10), (40, 40, 40))
            d = ImageDraw.Draw(folha)
            for k, (n, im) in enumerate(cel):
                im.thumbnail((larg, alt))
                x, y = 10 + (k % cols) * (larg + 10), 10 + (k // cols) * (alt + 34)
                folha.paste(im, (x, y + 22)); d.text((x, y + 4), n, fill=(255, 220, 120))
            folha.save(os.path.join(a.previa, f"recortes-{tipo}.jpg"), quality=82)
            print(f"prévia: recortes-{tipo}.jpg ({len(cel)} fotos)")
        return

    os.makedirs(destino, exist_ok=True)
    feitos, pulados, esperados = 0, 0, set()
    for nome in sorted(precisa):
        foto, tipos = fotos[nome], precisa[nome]
        im = None
        for tipo in ("capa", "texto"):
            if tipo not in tipos:
                continue
            prop, larguras, q = RECORTES[tipo]
            alvo = [(w, os.path.join(destino, f"{nome}-{tipo}-{w}.webp")) for w in larguras]
            esperados.update(os.path.basename(c) for _, c in alvo)
            if not a.forcar and all(os.path.isfile(c) for _, c in alvo):
                pulados += 1; continue
            im = im or abre(origem, foto)
            base = recorte(im, prop, foco_de(foto, tipo))
            for w, caminho in alvo:
                if w > base.width:
                    sys.exit(f"{nome}: o original é estreito demais para {w}px ({base.width}px no recorte)")
                v = base.resize((w, round(w / prop)), Image.LANCZOS)
                v.save(caminho, "WEBP", quality=q, method=6)
                feitos += 1
        if "social" in tipos:
            caminho = os.path.join(destino, f"{nome}-social.jpg")
            esperados.add(os.path.basename(caminho))
            if a.forcar or not os.path.isfile(caminho):
                im = im or abre(origem, foto)
                v = recorte(im, SOCIAL[0] / SOCIAL[1], foco_de(foto, "social")).resize(SOCIAL, Image.LANCZOS)
                v.save(caminho, "JPEG", quality=82, optimize=True, progressive=True)
                feitos += 1
            else:
                pulados += 1
    if a.limpar:
        for n in os.listdir(destino):
            if n not in esperados:
                os.remove(os.path.join(destino, n)); print(f"apagado   img/blog/{n}")
    total = sum(os.path.getsize(os.path.join(destino, n)) for n in os.listdir(destino))
    print(f"ok: {len(precisa)} foto(s), {feitos} arquivo(s) gravado(s), {pulados} já existiam; img/blog/ com {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
