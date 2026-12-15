# UI/UX Pro Max Skill — Designer para DeepSeek Harness (DSH)

[English](README.md) | **Português (Brasil)**

Este fork empacota o conjunto **UI UX Pro Max** do repositório original como **Agent Skills nativas do DeepSeek Harness (DSH)**. As sete skills são instaladas em `~/.dsh/skills` (ou `%USERPROFILE%\.dsh\skills` no Windows) já adaptadas, sem edição manual.

Este é o README principal do fork **ui-ux-pro-max-skill-designer-for-DSH**. O README original do upstream está preservado em [README-upstream.md](README-upstream.md).

Verificado no **DSH Desktop 0.3.0-rc.2 no Windows 11** com Python 3.14 e Node.js 24. O formato é o mesmo suportado pelo DSH no macOS e Linux; o instalador renderiza o comando do Python conforme o sistema.

## Instalação

Pré-requisitos:

- **Python 3** (recomendado 3.10+). As buscas e briefs principais usam apenas a biblioteca padrão.
- **Git** para clonar o fork (ou baixe o ZIP e rode o instalador da pasta extraída).
- **Node.js 18+** para os scripts auxiliares em JavaScript de `brand`, `design-system` e `ui-styling`. As skills só com Python funcionam sem Node.
- **DSH** com o provedor de skills por sistema de arquivos, que já vem habilitado no perfil base.

### Windows (PowerShell)

```powershell
git clone https://github.com/Miguel156/ui-ux-pro-max-skill-designer-for-DSH.git
cd ui-ux-pro-max-skill-designer-for-DSH
python dsh\install.py
```

### macOS / Linux

```bash
git clone https://github.com/Miguel156/ui-ux-pro-max-skill-designer-for-DSH.git
cd ui-ux-pro-max-skill-designer-for-DSH
python3 dsh/install.py
```

O destino padrão é `$DSH_SKILLS_DIR`, depois `<DSH_HOME>/skills`, depois `~/.dsh/skills`. O instalador substitui somente as sete skills que ele distribui e preserva as demais.

Opções:

```text
--project            instala em <diretório-atual>/.dsh/skills
--dest <dir>         diretório de skills explícito
--dry-run            apenas mostra o que seria feito
--python <comando>   sobrescreve o comando Python renderizado
```

O DSH monitora os diretórios de skills e atualiza o catálogo automaticamente.

## Usando no DSH

Abra uma nova conversa e invoque uma skill, por exemplo:

```text
/ui-ux-pro-max
/banner-design
/brand
/design
/design-system
/slides
/ui-styling
```

Ou apenas peça uma tarefa de UI/UX. As sete são instaladas juntas porque as auxiliares usam scripts irmãos (por exemplo `../design-system/scripts/search-slides.py`).

## Skills incluídas

| Skill | Função | Observações |
|---|---|---|
| `ui-ux-pro-max` | Estilos de UI, paletas, tipografia, diretrizes de UX, stacks, geração de design system e tokens | Python 3, sem pacotes externos |
| `brand` | Voz e identidade visual, diretrizes, validação de assets, extração de cores, sincronização de tokens | Node.js; sincroniza via `design-system` |
| `design` | Briefs/geração de logos, CIP e ícones SVG, além de playbooks de banners/slides/fotos sociais | Python 3; geração de imagens precisa de chave e rede |
| `design-system` | Arquitetura e validação de tokens, geração de tokens, busca e geração de slides HTML | Node.js e Python 3 |
| `banner-design` | Direção de arte, tamanhos e zonas seguras para banners | Apenas instruções |
| `slides` | Playbooks de apresentações HTML e buscas de slides | Usa scripts da skill irmã `design-system` |
| `ui-styling` | Referências de shadcn/ui + Tailwind, gerador de config e auxiliar de componentes | Python 3; `npx shadcn` precisa de Node e rede |

## Verificar a instalação

```powershell
python dsh\verify.py
```

```bash
python3 dsh/verify.py
```

O verificador roda **20 checagens offline**: existência das 7 skills, frontmatter, ausência de placeholders e marcadores exclusivos do Claude, buscas do `ui-ux-pro-max`, geração de design system, briefs de logo e CIP, busca e geração de slides, configuração do Tailwind, contexto de marca, sincronização de tokens entre skills irmãs e leitura de chaves em `$DSH_HOME/.env`. Testes de rede, navegador e APIs pagas ficam de fora.

Se instalou no escopo de projeto com `--project`, use `--project` também no `verify.py`.

## Dependências opcionais

- **Geração de logo, CIP e ícone (`design`)**: o Gemini é o provedor padrão e precisa de `google-genai` e `pillow`:

  ```bash
  python -m pip install google-genai pillow
  ```

  Salve as chaves em `~/.dsh/.env` (ou `$DSH_HOME/.env` quando `DSH_HOME` estiver definido). O ambiente do processo que iniciou o DSH e os locais legados `~/.claude` também funcionam:

  ```dotenv
  GEMINI_API_KEY=sua-chave
  # Provedores opcionais
  ATLASCLOUD_API_KEY=sua-chave
  MUAPI_API_KEY=sua-chave
  UBERLLM_API_KEY=sua-chave
  ```

  Atlas Cloud, MuAPI e UberLLM usam apenas a biblioteca padrão. Uma variável exportada dentro de uma única chamada de ferramenta não persiste para as próximas; use o `.env`.
- **Componentes shadcn/ui (`ui-styling`)**: `scripts/shadcn_add.py` usa `npx shadcn@latest`; precisa de Node.js, rede e projeto inicializado.
- **Captura de screenshots (`design`, `banner-design`)**: use o recurso de navegador/computer-use do DSH, Chrome headless, Playwright ou Puppeteer. Sem isso, entregue o HTML/CSS e marque a exportação PNG como pendente.
- **Imagens de fundo (`design-system`)**: o `fetch-background.py` pode usar rede; consulte os requisitos do provedor.

## O que foi adaptado para o DSH

Os arquivos originais de skills e integrações (`.claude/skills`, `src/`, `cli/` e os demais alvos) foram preservados, então Claude Code, Cursor, Windsurf e os outros alvos continuam funcionando. O README original do upstream foi preservado como `README-upstream.md`. O fork adiciona as cópias adaptadas e as ferramentas em `dsh/`:

- **Descoberta nativa**: `dsh/install.py` instala em `~/.dsh/skills`, no formato `<skill>/SKILL.md` com dados, scripts, templates e referências.
- **Caminhos relativos à base**: as instruções resolvem caminhos a partir do diretório da skill reportado pelo DSH (`Base directory for this skill:`), sem depender de `${CLAUDE_PLUGIN_ROOT}`.
- **Comandos amigáveis ao Windows**: o instalador detecta um comando Python 3 funcional (`python`, `py -3` ou `python3`) e substitui os exemplos com `{{PYTHON}}`, evitando o alias quebrado da Microsoft Store.
- **Ferramentas e invocação do DSH**: `AskUserQuestion` vira `ask_user_question`; `${...}`/`$ARGUMENTS` e comandos com dois-pontos (`/slides:create`, `/brand:update`) são substituídos por texto compatível com `/nome-da-skill`.
- **Credenciais persistentes**: os geradores também leem `$DSH_HOME/.env` e `~/.dsh/.env`; caminhos legados do Claude continuam como fallback.
- **Geração de slides portátil**: `generate-slide.py` na cópia DSH descobre a raiz do projeto pelo diretório atual (ou `DESIGN_SYSTEM_PROJECT_ROOT`), respeita `--output` no modo demo e lida com caminhos entre discos diferentes no Windows.
- **Sem pipes de shell inadequados**: exemplos de `brand` não usam mais `head`/`grep` que falham no PowerShell.

## Estrutura e atualização

```text
dsh/
  skills/          cópias adaptadas das 7 skills (geradas; não edite à mão)
  sync_skills.py   regenera dsh/skills a partir de .claude/skills
  install.py       instala as cópias no DSH
  verify.py        testes offline da instalação
README.md          guia principal (inglês)
README.pt-BR.md    este guia (português)
README-upstream.md README original do upstream
```

Para atualizar depois de puxar mudanças do upstream:

```bash
git fetch upstream
git merge upstream/main
python dsh/sync_skills.py
python dsh/sync_skills.py --check
```

Projeto original: **UI UX Pro Max**, de NextLevelBuilder — <https://github.com/nextlevelbuilder/ui-ux-pro-max-skill>. Licenças e atribuições originais foram preservadas.
