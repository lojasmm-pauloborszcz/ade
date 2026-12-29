---
name: deploy-local-lojasmm
description: Implantar, operar e diagnosticar projetos Lojas MM em Ubuntu WSL com Docker Engine, Compose, Sail, Kubernetes K3s, Arcane e HTTPS pelo Caddy no WSL em *.dev.lojasmm.com.br.
---

# Deploy local Lojas MM

Execute no Ubuntu do WSL como o proprietário de ~/code. No PowerShell use `wsl -d Ubuntu -- mm-local list`. Preserve os nomes canônicos do catálogo local. O catálogo pode estar vazio. Nunca presuma a existência de um repositório. Para novo site derive um slug DNS do APP_NAME, use https://<slug>.dev.lojasmm.com.br em APP_URL e preserve o nome de exibição. Bots sem HTTP dispensam domínio.

## Antes de iniciar

1. Leia AGENTS.md, README, Dockerfiles, scripts de entrada, Compose e apenas as chaves necessárias do ambiente. Identifique migrações automáticas, filas, bots e destinos de banco. Confirme que são de desenvolvimento antes de iniciar. Não revele segredos.
2. Confira `systemctl is-active docker k3s`, `docker info`, `kubectl get nodes`, `kubectl get pods -A`, disco do Windows e RAM. O Docker Engine é nativo do Ubuntu. K3s usa --docker. Não reative Docker Desktop. Use o cluster local /etc/rancher/k3s/k3s.yaml. Não use prune, down -v ou limpeza de volumes. Bancos podem compartilhar dados entre os modos.
3. Consulte `mm-local list` e `~/.local/bin/mm-local`. A configuração privada fica em ~/mm-local. O gerador lê o Compose efetivo e as opções locais da máquina. Não publique os manifests gerados, pois contêm segredos. Revise comandos, permissões, volumes, dependências, portas, aliases, HMR e inicialização, pois a conversão para Kubernetes não é integral. Confira se os arquivos .env baseados em exemplos já foram preenchidos.

## Catálogo por máquina

Registre em ~/mm-local/catalog.txt uma linha por aplicação disponível, no formato `pasta-relativa slug porta-host serviço [porta-interna]`. A pasta é relativa a ~/code. Para workers use porta 0. Descubra nomes e portas no repositório e confirme conflitos antes de cadastrar. Sem projetos, valide apenas o Arcane.

Se o Compose não for o padrão ou houver conflito de portas auxiliares, use ~/mm-local/overrides.json. Exemplo ilustrativo, sem criar este projeto automaticamente:

```json
{"meu-app":{"compose":"compose.dev.yaml","ports":{"frontend:5173":15173}}}
```

O caminho do Compose é absoluto ou relativo ao projeto. As portas são mapeadas por serviço e porta interna. No Kubernetes use ports e expose do Compose ou informe service_ports como lista de portas internas adicionais na entrada local do projeto. Mantenha o endereço HTTP principal no catálogo. Para projetos sem Compose próprio gere o arquivo privado em ~/mm-local/SLUG e referencie seu caminho absoluto. Nunca inclua opções específicas de um projeto no gerador distribuído.

## Arquivos exclusivos da máquina

Mantenha os arquivos gerados em ~/mm-local fora de qualquer repositório. Nunca adicione ao Git artefatos de deploy local. Antes e depois do deploy confira git status --short, git ls-files e git diff --cached --name-only. Para cada raiz Git, inclusive worktrees e repos aninhados, rode `mm-local git-guard /caminho/do/repo`. Se precisar de arquivo dentro do repo, prefira .mm-local/ ou registre o caminho relativo exato antes de criar, por exemplo `mm-local git-guard "$PWD" docker-compose.local.yml vite.local.config.js`. O comando usa info/exclude do próprio Git, não altera .gitignore compartilhado e rejeita arquivos no índice. Valide com git check-ignore -v e git ls-files. Em conflitos, gere o ajuste fora do repo. Preserve arquivos da equipe e mudanças existentes. Não use git rm --cached, skip-worktree, assume-unchanged ou add -f como solução automática. Não ignore genericamente Dockerfiles, diretórios docker ou os manifests do projeto. Para uma versão antiga de mm-local, compare e atualize o gerador antes de prosseguir.

## Escolha um modo por projeto

- `mm-local config SLUG` regenera e valida o Compose local e atualiza a cópia no Arcane. Faça mudanças duráveis na fonte ou no gerador. A regeneração substitui edições do painel.
- Compose via `mm-local up SLUG` e `mm-local down SLUG`. Preserve o runtime Sail quando existente. O Arcane em https://arcane.dev.lojasmm.com.br usa o socket local e lê ~/mm-local/projects. Acesso administrativo. Nunca publique o painel ou o socket na rede. Confira os contêineres ativos antes de iniciar pelo painel.
- Kubernetes via `mm-local install SLUG` para aplicar com zero réplicas se estiver parado, `mm-local kube SLUG` para construir e iniciar, `mm-local stop SLUG` para parar. Verifique `kubectl -n mm-SLUG get deploy,pods,svc`, eventos e logs. Encaminhamentos usam socat e unidades systemd do usuário mm-SLUG-*.service em loopback. Confira com `systemctl --user list-units 'mm-*'`. O Arcane exibe contêineres Docker. Use kubectl para operar recursos do cluster. Não reinicie contêineres k8s_ pelo painel.
- Pare o modo anterior e confirme o encerramento dos pods ou contêineres antes de alternar. Nunca abra o mesmo volume de banco em dois processos. Não execute todos os projetos simultaneamente por padrão.

## Domínios e validação

Cruze o catálogo com o Caddy e o arquivo hosts. Para novo projeto acrescente a entrada e o runtime ao gerador, escolha porta exclusiva em 127.0.0.1 e configure o vhost HTTPS conforme [Caddy no WSL](references/caddy-wsl.md). Verifique o nome exato, sem .test adicional. Confira Vite, public/hot, assets e WebSocket seguro. Valide o upstream e o HTTPS no Windows com a cadeia confiável. Registre os códigos HTTP e limitações. Um manifesto aceito ou um proxy com 502 não comprova que a aplicação funciona.