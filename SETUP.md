# Setup e personalização

Perfil gerado a partir de quadradinhos de contribuição. Todo o visual é SVG
produzido localmente por scripts Python; o README só referencia arquivos deste
repositório (sem serviços de terceiros, sem JavaScript, sem CSS externo).

## Publicar

1. Crie um repositório **público** com o mesmo nome do seu usuário
   (`thejoaomoura/thejoaomoura`) e envie estes arquivos para a branch `main`.
2. Em **Settings → Actions → General → Workflow permissions**, marque
   **Read and write permissions** (o workflow faz commit dos SVGs).
3. Rode **Actions → update-profile → Run workflow** uma vez. Depois disso ele
   executa todo dia às 06:17 UTC e a cada alteração em `config.json` ou `scripts/`.

## Rodar localmente

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/main.py            # busca dados, gera SVGs + README e valida
python scripts/main.py --offline  # regenera a partir de data/cache.json
python scripts/main.py --static   # sem animações (para capturas de tela)
python scripts/main.py --validate # só valida os SVGs existentes
python scripts/preview.py         # cria preview.html (dark e light lado a lado)
```

Requer Python 3.12+. O token é lido de `GH_TOKEN`/`GITHUB_TOKEN` ou, se
ausentes, de `gh auth token`. Ele nunca é gravado em arquivo nem impresso.

## Personalizar (`config.json`)

| Chave | O que controla |
| --- | --- |
| `locales` | Idiomas gerados; o primeiro é o padrão (`README.md`), os demais viram `README.<idioma>.md` e `assets/<idioma>/` |
| `i18n.<idioma>` | Traduções que sobrepõem `profile`, `about` e `footer` naquele idioma |
| `profile.display_name` | Texto do hero na fonte bitmap (A–Z, 0–9, acentos `´ \` ^ ~ ¨`, `. , - _ ' ! / & @`) |
| `profile.role`, `tagline`, `location` | Linhas de terminal do hero |
| `profile.linkedin`, `portfolio`, `email` | Chips da seção connect; campo vazio = chip omitido |
| `github.include_private` | `true` soma repositórios privados em linguagens, estrelas e contagem (exige `PROFILE_TOKEN`) |
| `github.exclude_languages` | Linguagens ignoradas na matriz |
| `portrait.*` | `grid` (resolução), `zoom`/`offset_x`/`offset_y` (enquadramento), `gamma`, `contrast`, `dither` |
| `about[]` | Commits da trajetória; `"pending": true` desenha o nó vazado |
| `stack[]` | Categorias e tecnologias; `icon` é o slug do Simple Icons |
| `projects.source` | `"pinned"` (fixados do perfil) ou `"manual"` com `projects.repos: ["dono/repo"]` |
| `projects.limit` | Quantidade de cards |

Cores e tipografia ficam em `scripts/svgkit.py` (`THEMES`, `FONT`).

**Nova tecnologia na stack:** baixe o ícone uma vez e depois referencie o slug.

```bash
python scripts/fetch_icons.py docker postgresql   # grava em scripts/icons.json
python scripts/fetch_icons.py claude@13.21.0      # ícone que só existe em outra versão
```

Um item da stack aceita `"color": "#RRGGBB"` para trocar a cor do catálogo.

Os ícones são do [Simple Icons](https://simpleicons.org) (CC0; 11.15 por padrão) e ficam
versionados no repositório.

## Tokens e permissões

- **`GITHUB_TOKEN` (padrão)** basta para tudo que é público: perfil, fixados,
  linguagens, estrelas e o calendário como aparece para visitantes. O workflow
  pede apenas `contents: write`.
- **Contribuições privadas** só entram nos números se você ativar
  *Settings → Profile → Include private contributions on my profile*, ou se
  usar um token pessoal.
- **`PROFILE_TOKEN` (opcional):** crie um token *classic* com escopos
  `read:user` e `repo` (ou *fine-grained* com acesso de leitura a metadados e
  conteúdo) e salve em *Settings → Secrets and variables → Actions*. O workflow
  o usa automaticamente quando existe. Com ele, commits, PRs e issues passam a
  incluir repositórios privados. Rodando localmente com o `gh` autenticado
  acontece o mesmo, então os números locais podem ser maiores que os do CI.

Nomes de repositórios privados nunca são escritos nos arquivos gerados; projetos
privados são descartados mesmo se estiverem fixados.

## Como os dados são tratados

- `data/cache.json` guarda a última resposta válida e `data/avatar.png` o último
  avatar. Se a API falhar, o script reutiliza o cache e nada é sobrescrito; sem
  cache, ele encerra com erro antes de tocar nos arquivos.
- Os arquivos só são regravados quando o conteúdo muda, e o workflow só faz
  commit se houver diff.
- **Commits, PRs e issues:** totais desde a criação da conta. **Stars e
  linguagens:** repositórios próprios, sem forks. **Streak:** calculada sobre
  todo o histórico de contribuições; os níveis de cor do calendário são os
  mesmos informados pela API.
- As barras de stats usam escala logarítmica para que valores pequenos e
  grandes caibam no mesmo eixo; o número exato fica acima de cada barra.

## Animações

SMIL nativo, compatível com SVG carregado via `<img>` no GitHub. Os atributos
base de cada elemento descrevem o estado final, então um renderizador sem
suporte a animação mostra a peça completa. Os ~2.200 quadradinhos do hero são
agrupados em 48 grupos animados; o calendário anima por coluna.

## Estrutura

```
config.json            dados do perfil
scripts/main.py        orquestra coleta, geração, README e validação
scripts/github_api.py  GraphQL + REST
scripts/pixel_*.py     retrato (Pillow) e fonte bitmap
scripts/generate_*.py  um gerador por seção
scripts/svgkit.py      paleta, tipografia e primitivas SVG
assets/{dark,light}/   SVGs gerados
data/                  cache da API e avatar
```
