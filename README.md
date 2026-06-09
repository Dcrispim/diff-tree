# diff-tree

Gera uma árvore aninhada com a contagem de linhas alteradas (adicionadas/removidas) por arquivo e diretório a partir de um `git diff`. A saída pode ser **JSON** ou um **visualizador HTML interativo** autocontido com treemap (D3) e rankings.

## Requisitos

- Python 3.7+ (sem dependências externas)
- `git` disponível no `PATH`

## Uso

```bash
python3 main.py <base_dir> <branch_main> [opções]
```

| Argumento     | Descrição                                                        |
| ------------- | ---------------------------------------------------------------- |
| `base_dir`    | Caminho para o repositório git.                                  |
| `branch_main` | Branch base usada como referência do diff.                       |

### Opções

| Opção                | Descrição                                                                                                          |
| -------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `-o`, `--output ARQ` | Grava a saída em um arquivo (padrão: stdout).                                                                     |
| `--two-dot`          | Usa diff de dois pontos (diff completo contra a ponta da branch). O padrão é três pontos (`branch...HEAD`).        |
| `--html`             | Gera o visualizador HTML interativo em vez de JSON.                                                               |

### Dois pontos vs. três pontos

- **Três pontos (padrão)** — `git diff branch...HEAD`: mostra apenas o que a branch atual mudou desde o ponto de divergência com a base.
- **Dois pontos** (`--two-dot`) — `git diff branch`: mostra o diff completo entre o estado atual e a ponta da branch base.

## Exemplos

```bash
# JSON no stdout: o que a branch atual mudou em relação a main
python3 main.py . main

# Salva o JSON em um arquivo
python3 main.py . main -o diff.json

# Visualizador HTML interativo
python3 main.py . main --html -o diff.html

# Diff completo (dois pontos) contra develop
python3 main.py /caminho/repo develop --two-dot --html -o diff.html
```

## Funcionalidades

### Saída JSON

Árvore aninhada onde cada nó traz `add` (linhas adicionadas), `sub` (linhas removidas) e `children` (subnós), agrupados por diretório e arquivo. Renomeações no formato `dir/{old => new}/file` são resolvidas para o caminho novo.

```json
{
  "src": {
    "add": 42,
    "sub": 10,
    "children": {
      "main.py": { "add": 42, "sub": 10 }
    }
  }
}
```

### Visualizador HTML (`--html`)

Página única autocontida (D3 via CDN) com:

- **Treemap interativo** — área proporcional ao volume de mudanças; cores indicam o predomínio entre adições (verde), remoções (vermelho) e misto (laranja).
- **Drill-down** — clique em uma pasta para navegar para dentro dela; breadcrumb para voltar.
- **Alternância de métrica** — dimensione por `total`, `add` ou `sub`.
- **Tooltip** — detalhes de cada nó (adicionadas, removidas, total, saldo de adições, número de filhos).
- **Rankings** — top arquivos modificados e hotspots (pastas) com barras de proporção add/sub; clicar foca o item no treemap.
- **Estatísticas globais** — contagem de arquivos e totais de `+`/`−`/Δ no cabeçalho.

## Estrutura do projeto

| Arquivo         | Responsabilidade                                                                 |
| --------------- | -------------------------------------------------------------------------------- |
| `main.py`       | CLI, execução do git, parsing do `--numstat`, montagem da árvore e renderização. |
| `template.html` | Markup, CSS e JS do visualizador. O JSON é injetado no placeholder `__TREE_DATA_JSON__`. |

> O HTML é montado em runtime lendo `template.html`; os dois arquivos devem ser distribuídos juntos.
