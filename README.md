# Visage Concept

Site da Visage Concept, salão de beleza masculino com visagismo no Portugal Center, Lagoa Nova, Natal/RN.
Endereço de produção: https://visageconcept.com.br (GitHub Pages, branch `main`).

HTML, CSS e JavaScript puros. O início não tem etapa de build; o blog e as páginas de serviço saem de um gerador em
Python (só biblioteca padrão), e o resultado gerado também fica no repositório.

## O que tem aqui

- `index.html`: a página inicial (CSS e o script da página embutidos, por velocidade).
- `assets/site.js`: código comum a todas as páginas: botões de WhatsApp, aviso de cookies, menu do celular e janela de privacidade.
- `assets/visage.css`: folha comum do blog e das páginas de serviço (mesmos tokens, topo e rodapé do início).
- `assets/fontes/`: Cormorant Garamond e Jost em woff2, só os pesos usados e o subconjunto latino (licença OFL, arquivos `OFL-*.txt`).
- `img/` e `video/`: fotos (webp) e os vídeos da abertura. As fotos têm uma versão menor (`-560`, `-600`, `-640` ou `-900` no nome) para o `srcset`.
  `img/blog/`: fotos do blog, feitas pelo `ferramentas/fotos_blog.py` (não editar à mão).
- `blog/`: gerado pelo `ferramentas/gerar.py` (não editar à mão).
- `ferramentas/`: `gerar.py` (blog e páginas de serviço), `fotos_blog.py` e `fotos-blog.json` (fotos do blog, veja
  abaixo), `indexnow.py` (aviso aos buscadores) e `modelos/`.
- `404.html`, `favicon.svg`, `apple-touch-icon.png`, `robots.txt`, `sitemap.xml` (os dois últimos refeitos pelo gerador).
- `<chave>.txt`: a chave do IndexNow (pública por desenho, veja abaixo).
- `CNAME` (domínio) e `.nojekyll` (o GitHub Pages serve os arquivos como estão).
- `_entrada/`: material de trabalho, fora do git.

O número do WhatsApp fica na constante `ZAP` do `assets/site.js` (e no `telephone` do JSON-LD do `index.html`).

## Medição (ClickMetrics e Google Ads) e aviso de cookies

- O pixel do ClickMetrics (site `st_F2o89erJ8liVoEZb`) está no `<head>` de todas as páginas, entre as marcas
  `<!-- comum:pixel:inicio -->` e `<!-- comum:pixel:fim -->` do `index.html`. Ele começa com a medição desligada.
- O aviso de cookies (`assets/site.js`) tem **só o botão Aceitar** (decisão do Maraca em 30/11/2026; antes tinha Recusar e
  Personalizar). O aceite (medição + marketing) fica no navegador (`localStorage`, chave `visage_consentimento`) por 12
  meses. Na volta, o trecho do `<head>` aplica o aceite antes de contar a visita. Quem recusou no aviso antigo vê o aviso
  de novo. Sem o aceite, nada é medido.
- Antes do aceite só saem o `px.js` e o `/t/config` (configuração do site, sem dado da pessoa). Nada vai para o `/t/collect`.
- Eventos: `page_view` (visita) e `whatsapp_click` em todo botão `data-zap`, com `origem` (o `data-orig` do botão),
  `tipo` e, nos botões da equipe, `profissional`. O clique sai na hora: o pixel manda a fila no `pagehide`, e o
  `site.js` dispara esse aviso logo depois do clique, porque o WhatsApp tira a pessoa da página.
- Não há mais "Preferências de cookies" no rodapé nem na janela de privacidade (sem opções, não há o que reabrir).
- **Google Ads** (conta Visage Concept 408-657-2786, tag `AW-18440054276`), no mesmo bloco `comum:pixel`. Começa com o
  Consent Mode todo negado e o `gtag.js` **só é baixado depois do aceite de marketing** (`window.visageGoogle`, chamado
  pelo trecho do `<head>` na volta e pelo `site.js` na escolha). Sem marketing, nada vai ao Google e os cookies `_gcl_*`
  são apagados.
- Conversões do Google Ads (só com marketing aceito), disparadas no `assets/site.js` (constante `CONV`):
  - `[FGT] Site - Clique no WhatsApp` (principal, categoria Contato, id 7923547877), rótulo `5VE8COX9nsIdEITM89hE`,
    em todo botão `data-zap`;
  - `[FGT] Site - Como chegar (Maps)` (secundária, categoria Obter direções, id 7923615720), rótulo
    `RCjgCOiPo8IdEITM89hE`, nos links `data-rota` ("Como chegar" e "Abrir no Google Maps"). O ClickMetrics recebe o
    mesmo clique como `como_chegar`.

## Blog e páginas de serviço

Os textos chegam em Markdown com frontmatter, na pasta do conteúdo (hoje
`C:\Users\Matbu\Documents\FORGET\Visage Concept\seo-2026-11`, com `posts/` e `paginas/`). Para gerar, na pasta do repositório:

```
python ferramentas/gerar.py --conteudo "C:\Users\Matbu\Documents\FORGET\Visage Concept\seo-2026-11"
```

Opções: `--site <pasta>` escreve numa cópia (bom para testar) e `--hoje AAAA-MM-DD` simula a data.

Campos do frontmatter de um texto (modelo do briefing dos redatores): `id`, `titulo_seo`, `descricao`, `slug`,
`palavra_chave`, `secundarias`, `cluster`, `tipo` (`pilar` ou `satelite`), `intencao`, `autor`, `atualizado_em`,
`publicado_em` (AAAA-MM-DD), `imagem_capa_ideia`, `imagem_capa_alt`, `lacuna_serp`. A página de serviço usa o mesmo
formato com `tipo: "pagina_local"`, mais `servico` e `preco_texto`. `lacuna_serp`, `imagem_capa_ideia` e `intencao`
nunca vão para o HTML.

O que o gerador faz:

- `blog/<slug>/index.html` para cada texto: trilha, H1, autor, datas, tempo de leitura, capa (com foto quando o texto
  tem foto ligada, veja "Fotos do blog"; senão, tipográfica), sumário nos textos-guia (pilares), o texto com as fotos
  do meio, a chamada para o WhatsApp (`data-orig="blog-<slug>"`), textos do mesmo grupo e o link para o pilar. JSON-LD
  `BlogPosting` e `BreadcrumbList`.
- `<slug>/index.html` para cada página de serviço: H1, texto, preço, endereço com "Como chegar" e WhatsApp. JSON-LD
  `Service` ligado ao `@id` da barbearia (`https://visageconcept.com.br/#barbearia`) e `BreadcrumbList`.
- `blog/index.html` (textos por grupo e por data), `blog/<grupo>/` quando o grupo tem 3 textos ou mais, `blog/feed.xml`
  (RSS), `sitemap.xml` com `lastmod` e `robots.txt`.
- No `index.html`, só a região do Diário (entre `<!-- diario:inicio -->` e `<!-- diario:fim -->`), que passa a listar
  os 6 textos mais recentes; sem texto publicado, volta a lista "Em breve" de `ferramentas/modelos/diario-em-breve.html`.
- Texto com `publicado_em` no futuro fica de fora até a data (rodar o gerador de novo no dia).
- Texto ou página que saiu da pasta tem a página apagada na próxima geração.
- `capa.jpg` (1200×675) para redes sociais em cada texto e página. Texto com foto de capa: cópia do recorte
  `img/blog/<foto>-social.jpg` (não precisa de Pillow). Sem foto: capa tipográfica, se o Pillow e o fontTools estiverem
  instalados; sem eles, usa a capa que já existir ou `img/og.jpg`. Atenção: numa máquina com Pillow e fontTools, as
  páginas de serviço também ganham a capa tipográfica (e o `og:image` delas passa de `img/og.jpg` para `capa.jpg`).
  Para gerar sem isso, rode `python -I -S ferramentas/gerar.py --conteudo ...` (o `-S` deixa o Pillow de fora; a capa
  com foto do blog é cópia de arquivo e continua funcionando).

### Fotos do blog

Fotos reais da Visage (ensaio WAVE DAY de set/2026 e as do Gabriel de 18/11/2026). Os originais ficam **fora** do
repositório; só as versões otimizadas entram, em `img/blog/`.

- `ferramentas/fotos-blog.json` guarda tudo: em `fotos`, cada foto (arquivo original relativo à pasta dos originais,
  texto alternativo e o foco de cada recorte, de 0 = topo a 1 = base); em `posts`, por slug, a foto de `capa` e as fotos
  do `texto` (`secao: N` põe a foto no fim da seção N, contando os H2 a partir de 1; `legenda` é opcional;
  `"formato": "retrato"` usa o recorte 4:5, mais estreito, bom para retrato de pessoa).
- `ferramentas/fotos_blog.py` gera, a partir dos originais, `<foto>-capa-<360|640|800|1080>.webp` (4:5),
  `<foto>-texto-<640|1080|1360>.webp` (3:2) e `<foto>-social.jpg` (1200×675), só os recortes que cada foto usa:
  ```
  python ferramentas/fotos_blog.py --origem "C:\Users\Matbu\Downloads\visage-fotos-blog-2026-11-30\orig"
  python ferramentas/fotos_blog.py --previa <pasta>   # folhas JPG com os recortes, para conferir o foco
  python ferramentas/fotos_blog.py --limpar           # apaga de img/blog/ o que não é mais usado
  ```
  Arquivo que já existe não é refeito (use `--forcar` depois de mudar o foco). Depois, rodar o `gerar.py`.
- O gerador põe a capa num arco (como as aberturas da fachada), com `fetchpriority="high"` e `preload` no `<head>`;
  as fotos do texto entram como `<figure>` com `loading="lazy"`; os cartões do Diário (`blog/index.html`) e das páginas
  de grupo ganham a miniatura da capa. O Diário da página inicial e os "Continue lendo" ficam sem foto.
- Texto sem entrada no JSON (ou com arquivo faltando em `img/blog/`, o que vira AVISO) continua com a capa tipográfica.
- Só fotos da equipe (Gabriel, Jarlan, Lucas e Roberto) mostram o rosto na capa; cliente aparece de costas, de perfil
  ou coberto. Nada de antes e depois.

Conferências (ERRO não grava nada; AVISO só avisa):

- campos obrigatórios, datas, `slug` e `tipo`; slug repetido ou reservado;
- preço da página de serviço igual ao da carta do `index.html` (também quando o `preco_texto` cita vários serviços);
- valores de tabela no texto (`| Corte | a partir de R$ 90 |`) contra a carta;
- link interno para texto ou página que não existe; palavra-chave fora do H1; tamanho do título e da descrição.

Topo, menu, rodapé, pixel e janela de privacidade das páginas geradas são copiados do `index.html` (marcas
`<!-- comum:topo -->`, `<!-- comum:rodape -->`, `<!-- comum:priv -->` e `<!-- comum:pixel -->`). Mudou no início,
basta gerar de novo. O pixel e a janela de privacidade da `404.html` também são atualizados pelo gerador.

## Rodar localmente

Na pasta do projeto:

```
python -m http.server 8000
```

e abrir http://localhost:8000. Os caminhos do blog começam com `/`, então use o servidor (abrir o arquivo direto não
funciona nessas páginas). Localmente o `/t/config` do ClickMetrics dá erro de CORS: ele só aceita o domínio de produção.

## Publicar

1. Rodar o gerador e conferir as páginas no servidor local.
2. `git add -A`, commit e push na `main`. O GitHub Pages publica sozinho em 1 ou 2 minutos.
3. Com o site no ar, avisar os buscadores pelo IndexNow (abaixo).

### Primeira configuração do GitHub Pages (já feita)

1. Settings › Pages › Build and deployment › Source: "Deploy from a branch", branch `main`, pasta `/ (root)`.
2. Settings › Pages › Custom domain: `visageconcept.com.br` (o arquivo `CNAME` já traz o domínio).
3. DNS na Hostinger: registros **A** de `@` para `185.199.108.153`, `185.199.109.153`, `185.199.110.153` e
   `185.199.111.153`; **CNAME** de `www` para `mmaraca.github.io`; sem outros A ou AAAA em `@`.
4. Depois que o GitHub confirmar o DNS, marcar **Enforce HTTPS**.

## IndexNow (Bing e outros)

A chave fica no arquivo `0bd0119755f8bba04de00dc3885d7c23.txt` na raiz (publicado em
`https://visageconcept.com.br/0bd0119755f8bba04de00dc3885d7c23.txt`). Ela é pública: só prova que o aviso vem do dono do domínio.

O script só simula, a menos que receba `--enviar`. Rodar depois do push, com o site no ar:

```
python ferramentas/indexnow.py --sitemap --desde 2026-12-01             # mostra o que seria enviado
python ferramentas/indexnow.py --sitemap --desde 2026-12-01 --enviar    # envia para https://api.indexnow.org/indexnow
python ferramentas/indexnow.py https://visageconcept.com.br/blog/um-texto/ --enviar
```

`--desde` filtra pelo `lastmod` do sitemap. Respostas: 200 ou 202 recebido; 403 chave não encontrada no ar; 422 URL
fora do domínio; 429 muitos pedidos. O Google não usa o IndexNow: para ele vale o sitemap no Search Console.
