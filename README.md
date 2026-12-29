# ade

Skills das Lojas MM para ferramentas de codificação: Claude Code, Codex, Cursor, Antigravity, Gemini CLI, GitHub Copilot e OpenCode.

| Skill | Para que serve |
| --- | --- |
| [atualizar-wiki-github](skills/atualizar-wiki-github/SKILL.md) | Atualiza a wiki do GitHub a partir do que mudou no código |
| [deploy-local-lojasmm](skills/deploy-local-lojasmm/SKILL.md) | Implanta, opera e diagnostica projetos no ambiente local |
| [setup-lojasmm](skills/setup-lojasmm/SKILL.md) | Instala e repara o ambiente local no Windows com WSL |

## Instalar

Use o [mm-skills](https://github.com/lojasmm-pauloborszcz/mm-skills). Ele encontra suas ferramentas, instala as skills com as dependências e avisa quando há versão nova.

Linux ou WSL:

```sh
curl -fsSL https://github.com/lojasmm-pauloborszcz/mm-skills/releases/latest/download/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://github.com/lojasmm-pauloborszcz/mm-skills/releases/latest/download/install.ps1 | iex
```

Depois, abra um terminal novo e rode `mm-skills`. Windows e WSL são instalações separadas.

## Adicionar uma skill

1. Crie `skills/<nome>/SKILL.md`. O campo `name` deve ser igual ao nome da pasta.
2. Se a skill exigir programas ou outra skill, crie `skills/<nome>/skill.toml`:

   ```toml
   schema = 1
   sistemas = ["linux", "windows"]
   dependencias = ["outra-skill"]

   [[programas]]
   nome = "Git"
   comandos = ["git"]            # basta um deles existir
   instalar.linux = "sudo apt install git"
   instalar.windows = "winget install Git.Git"
   ```

   Um programa só é checado nos sistemas que aparecem em `instalar`.
3. Rode `python3 scripts/validar.py` e abra um pull request.

**Este repositório é público.** Não inclua senhas, tokens, IPs, nomes de servidores, dados pessoais ou arquivos `.env`. O CI procura segredos conhecidos, mas não substitui a revisão. Tudo o que entra no `main` chega às máquinas da equipe.
