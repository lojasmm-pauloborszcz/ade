#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]]
cd /etc/caddy
umask 022
if [[ ! -f mm-ca-id ]]; then
  printf 'mm-%s\n' "$(sha256sum /etc/machine-id | cut -c1-12)" >mm-ca-id
fi
id=$(cat mm-ca-id)
[[ $id =~ ^mm-[a-f0-9]{12}$ ]]
if [[ ! -f mm-pki.conf ]]; then
cat >mm-pki.conf <<EOF
pki {
 ca $id {
  name "Lojas MM Development CA - $id"
  root_cn "Lojas MM Development Root CA - $id"
  intermediate_cn "Lojas MM Development Intermediate CA - $id"
 }
}
EOF
fi
if ! grep -Fq 'import /etc/caddy/mm-pki.conf' Caddyfile; then
 grep -q '^ skip_install_trust$' Caddyfile || exit 1
 cp -n Caddyfile Caddyfile.before-mm-ca
 sed -i '/^ skip_install_trust$/a\ import /etc/caddy/mm-pki.conf' Caddyfile
fi
runuser -u caddy -- env HOME=/var/lib/caddy caddy validate --config /etc/caddy/Caddyfile
ca=/var/lib/caddy/.local/share/caddy/pki/authorities/$id/root.crt
openssl x509 -in "$ca" -noout -subject -fingerprint -sha256
