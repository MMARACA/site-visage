# Visage Concept

Site de página única da Visage Concept, salão de beleza masculino com visagismo no Portugal Center, Lagoa Nova, Natal/RN.
Endereço de produção: https://visageconcept.com.br

HTML, CSS e JavaScript puros, sem etapa de build. Tudo o que o site usa está neste repositório:

- `index.html`: a página (estilos e scripts embutidos);
- `img/` e `video/`: fotos (webp) e os vídeos da abertura;
- `404.html`, `favicon.svg`, `apple-touch-icon.png`, `robots.txt`, `sitemap.xml`;
- `CNAME` (domínio) e `.nojekyll` (o GitHub Pages serve os arquivos como estão).

O número do WhatsApp fica na constante `ZAP` no script do `index.html`.

## Rodar localmente

Na pasta do projeto:

```
python -m http.server 8000
```

e abrir http://localhost:8000. Abrir o arquivo direto (file://) também funciona, mas o mapa do Google e o vídeo se comportam melhor pelo servidor local.

## Publicar no GitHub Pages

1. Enviar este repositório para o GitHub (branch `main`).
2. No repositório: Settings › Pages › Build and deployment › Source: "Deploy from a branch", branch `main`, pasta `/ (root)`.
3. Em Settings › Pages › Custom domain, conferir `visageconcept.com.br` (o arquivo `CNAME` já traz o domínio).
4. No DNS da Hostinger, para o domínio `visageconcept.com.br`:
   - registros **A** de `@` para `185.199.108.153`, `185.199.109.153`, `185.199.110.153` e `185.199.111.153`;
   - registro **CNAME** de `www` para `mmaraca.github.io`;
   - apagar registros A ou AAAA antigos de `@` que apontem para outro lugar.
5. Quando o GitHub confirmar o DNS (pode levar algumas horas), marcar **Enforce HTTPS** em Settings › Pages.
