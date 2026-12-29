---
name: atualizar-wiki-github
description: Atualizar a wiki do GitHub do projeto atual a partir do que mudou no código desde a última sincronização, ou criar suas primeiras páginas. Use quando pedirem para atualizar, sincronizar, revisar, gerar ou publicar a wiki do GitHub, ou para documentar na wiki mudanças já integradas. Não use para a pasta wiki/ ou docs/ versionada dentro do repositório.
---

# Atualizar a wiki do GitHub

A wiki do GitHub é um repositório Git separado (`<repo>.wiki.git`). O script [wiki.py](scripts/wiki.py) cuida do clone, do intervalo de commits, da validação e da publicação. Você decide o que mudou para quem lê e escreve o texto.

Execute os comandos na raiz do projeto. `$SKILL` é o diretório deste arquivo.

## Autorização

- Pedido para atualizar, sincronizar ou publicar autoriza o push **somente na wiki deste projeto**. Publique ao final, sem pedir nova confirmação.
- Pedido de prévia, rascunho, revisão ou análise termina em `publicar --simular`.
- Nunca faça commit, checkout, stash ou edição no repositório do projeto. Nunca use push forçado.
- Remover ou renomear páginas quebra links externos. Faça isso apenas se for pedido, com `--permitir-remocao`.

## 1. Preparar

```sh
python3 "$SKILL/scripts/wiki.py" preparar
```

O comando busca o branch padrão, clona ou atualiza a wiki em `~/.cache/wiki-github/` e mostra a pasta da wiki, o commit de origem, os commits e os arquivos alterados. Opções:

- `--ref <ref>` documenta outra referência. Sem ela vale o branch padrão, mesmo que o checkout esteja em outro branch, para não documentar o que ainda não foi integrado.
- `--desde <ref>` define o início do intervalo.
- `--dir <pasta>` usa um clone existente da wiki. Repita a opção nos demais comandos.

Interprete a base informada:

- **marcador**: commit gravado pela última publicação da skill. É confiável.
- **data**: estimativa pela última edição da wiki. Uma edição manual pode ter deixado mudanças anteriores de fora. Confira também as páginas dos assuntos alterados.
- **completa**: não há base. Compare a wiki inteira com o projeto.

Se o comando parar:

- **Wiki inexistente ou sem acesso**: o GitHub só cria o repositório da wiki quando a primeira página é salva pelo site. Informe o link exibido e peça para a pessoa salvar uma página qualquer. Não crie a wiki por outro caminho. Se quiserem adiantar, escreva o rascunho em uma pasta temporária fora do projeto.
- **Alterações pendentes na pasta da wiki**: são de uma execução interrompida ou de outra pessoa. Mostre-as e confirme se devem ser aproveitadas. Não descarte por conta própria.

## 2. Entender o que mudou

1. Leia `Home.md`, `_Sidebar.md` e as páginas ligadas aos assuntos alterados. Observe idioma, tom, títulos, numeração de figuras e formato de links. O padrão existente prevalece sobre qualquer preferência sua.
2. Leia o `AGENTS.md` ou `CLAUDE.md`, o README e a documentação interna do projeto. São pistas, não provas.
3. Investigue os commits relevantes pelo código. Mensagens de commit não bastam. Leia sempre no commit de origem, pois o checkout pode estar em outro branch:

```sh
git diff <base> <origem> -- <caminho>
git show <origem>:<arquivo>
git grep -n <termo> <origem>
```

4. Relacione cada mudança a uma página. Pesquise na wiki rotas, telas, variáveis, comandos e termos antigos, pois a mesma regra pode aparecer em várias páginas.

Merece atualização o que muda a vida de quem usa, opera ou desenvolve o sistema: regras de negócio, permissões, fluxos, telas, integrações, variáveis de ambiente, instalação, arquitetura e convenções. Refatoração interna, formatação, dependências menores e testes normalmente não merecem.

Se nada relevante mudou, diga isso e encerre sem publicar.

## 3. Escrever

- Edite só os trechos afetados. Preserve o restante, inclusive textos manuais corretos, imagens e vídeos.
- Descreva o estado atual, não o histórico. Evite "agora", "foi alterado" e listas de commits.
- Afirme apenas o que o código confirma. Não invente motivos, prazos ou responsáveis. Leve as dúvidas para o relatório final.
- Crie página apenas quando o assunto não couber em uma existente. Use nome `Com-Hifens.md` e inclua em `_Sidebar.md` e no índice da Home, se houver.
- Não comece com um H1 igual ao nome da página, pois o GitHub já mostra o título.
- Entre páginas use `[Texto](Nome-da-Pagina)`, sem `.md`. Imagens usam caminho relativo, como `images/arquivo.png`. Para o código, use links completos do GitHub.
- Se uma imagem ficou desatualizada, corrija o texto e aponte a imagem no relatório. Diagramas novos podem usar blocos `mermaid`.
- Não publique segredos, valores de `.env`, dados pessoais, nem endereços internos que a wiki ainda não exponha. Em repositório público, a wiki também é pública. Cite só o nome das variáveis.

Na primeira documentação, comece pequeno: `Home.md`, `_Sidebar.md`, visão geral, instalação, arquitetura e os principais fluxos comprovados no código.

## 4. Validar e publicar

```sh
python3 "$SKILL/scripts/wiki.py" verificar
python3 "$SKILL/scripts/wiki.py" publicar --simular -m "docs: descreve a mudança"
python3 "$SKILL/scripts/wiki.py" publicar -m "docs: descreve a mudança"
```

Leia o diff completo com `git -C <pasta> diff` antes de publicar e confira cada afirmação com o código. Siga o estilo de mensagens do histórico da wiki.

Problemas novos bloqueiam a publicação. Os que já existiam aparecem como aviso: corrija os que estiverem nas páginas editadas e relate os demais. O script grava no commit a linha `Wiki-Source: <commit>`, usada como base na próxima execução. Não a remova.

Se o push for recusado porque alguém editou a wiki, o commit fica salvo na pasta. Integre a versão remota com `git -C <pasta> pull --rebase`, resolva conflitos preservando a edição da outra pessoa, valide e publique de novo.

## 5. Relatar

Responda de forma curta: link da wiki, páginas alteradas e o motivo de cada uma, intervalo de commits analisado, e o que ficou pendente (dúvidas, imagens desatualizadas, problemas antigos). Diga claramente se publicou ou apenas simulou.
