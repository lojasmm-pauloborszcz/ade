#!/bin/bash
set -euo pipefail
slug=${1:?slug}
port=${2:?porta}
[[ $slug =~ ^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$ && $port =~ ^[1-9][0-9]{0,4}$ && $port -le 65535 ]]
host=$slug.dev.lojasmm.com.br
id=$(cat /etc/caddy/mm-ca-id)
[[ $id =~ ^mm-[0-9a-f]{12}$ ]]
render(){
cat <<EOF
http://$host {
 bind 127.0.0.1
 redir https://$host{uri} 308
}
https://$host {
 bind 127.0.0.1
 tls {
  issuer internal {
   ca $id
  }
 }
 reverse_proxy 127.0.0.1:$port
}
EOF
}
if [[ ${3:-} == preview ]]; then render; exit; fi
[[ $EUID == 0 ]]
cd /etc/caddy
grep -Fxq 'import /etc/caddy/mm-sites/*.caddy' Caddyfile
exec 9>/run/lock/mm-caddy.lock
flock 9
dest="mm-sites/$slug.caddy"
if [[ -e $dest ]]; then
 if ! cmp -s "$dest" <(render); then
  grep -Fxq "https://$host {" "$dest" && grep -Fxq " reverse_proxy 127.0.0.1:$port" "$dest" && grep -Fxq "   ca $id" "$dest" || { echo "Conflito: $dest"; exit 1; }
  echo "Preservando rotas locais: $dest"
 fi
else
 trap 'rm -f -- "$dest"' EXIT
 render > "$dest"
 chmod 644 "$dest"
fi
runuser -u caddy -- env HOME=/var/lib/caddy caddy validate --config /etc/caddy/Caddyfile
systemctl enable caddy
systemctl reload-or-restart caddy
trap - EXIT
