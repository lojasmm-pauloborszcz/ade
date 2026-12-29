# ade

Skills das Lojas MM para ferramentas de codificação: Claude Code, Codex, Cursor, Antigravity, Gemini CLI, GitHub Copilot e OpenCode.

| Skill | Para que serve |
| --- | --- |
| [atualizar-wiki-github](skills/atualizar-wiki-github/SKILL.md) | Atualiza a wiki do GitHub a partir do que mudou no código |
| [deploy-local-lojasmm](skills/deploy-local-lojasmm/SKILL.md) | Implanta, opera e diagnostica projetos no ambiente local |
| [setup-lojasmm](skills/setup-lojasmm/SKILL.md) | Instala e repara o ambiente local no Windows com WSL |

## Instalar

O instalador `mm-skills` está em desenvolvimento. Enquanto isso, com Node instalado:

```sh
npx skills add lojasmm-pauloborszcz/ade
```

Ao escolher `setup-lojasmm`, escolha também `deploy-local-lojasmm`. O `npx skills` não instala dependências sozinho.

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
