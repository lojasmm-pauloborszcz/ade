# Caddy no Ubuntu WSL

O proxy roda como serviço systemd caddy. O Caddyfile em /etc/caddy importa /etc/caddy/mm-sites/*.caddy. Cada site escuta apenas em 127.0.0.1, redireciona HTTP para HTTPS e usa issuer internal com o identificador persistente de /etc/caddy/mm-ca-id. O Windows resolve os nomes em hosts. A raiz pública precisa estar em LocalMachine/Root com a impressão SHA-256 conferida. Verifique a cadeia da CA Lojas MM em Firefox, Chrome e Edge, inclusive a confiança nas raízes do sistema pelo Firefox. Não copie chaves privadas.

Na skill setup-lojasmm, use scripts/windows.ps1 -Action Site -Slug SLUG -Port PORTA. Se o agente estiver no Ubuntu, execute sudo bash scripts/site.sh SLUG PORTA e confira a entrada no hosts do Windows separadamente. Use preview como terceiro argumento para inspecionar a configuração sem alterar o sistema. Em conflito compare as rotas existentes antes de editar. Valide com sudo -u caddy -H caddy validate --config /etc/caddy/Caddyfile e sudo systemctl reload caddy. Confira journalctl -u caddy.

Preserve os nomes do catálogo local. Arcane usa 3552. Descubra a porta da aplicação e os caminhos de assets e HMR em cada projeto. Se necessário, inclua um matcher de caminho antes do proxy principal ou um segundo listener HTTPS em loopback no arquivo local do site. Verifique public/hot, origem, WSS e clientPort conforme o projeto. O Caddy encaminha WebSocket automaticamente.

Teste o upstream no Ubuntu e no Windows. Valide a cadeia HTTPS no Windows com Invoke-WebRequest. Um 502 indica que o proxy respondeu, mas o upstream precisa de diagnóstico. Se houver outro serviço nas portas 80, 443 ou em uma porta auxiliar, identifique o proprietário nos dois sistemas. Não derrube serviços de terceiros.
