#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
case "${1:-check}" in
check)
  ps -p 1 -o comm=
  df -h / /mnt/c
  free -h
  for tool in docker kubectl socat mm-local caddy; do command -v "$tool" || echo "Ausente: $tool"; done
  systemctl is-active docker k3s caddy || true
  exit;;
caddy)
  [[ $EUID == 0 ]]
  umask 022
  if [[ ! -e /etc/caddy/Caddyfile ]] && ! command -v caddy >/dev/null; then
    apt-get update
    systemctl mask --runtime caddy.service
    trap 'systemctl unmask --runtime caddy.service' EXIT
    DEBIAN_FRONTEND=noninteractive apt-get install -y caddy
    systemctl unmask --runtime caddy.service
    trap - EXIT
    cp -n /etc/caddy/Caddyfile /etc/caddy/Caddyfile.original
    printf '{\n auto_https disable_redirects\n skip_install_trust\n}\nimport /etc/caddy/mm-sites/*.caddy\n' >/etc/caddy/Caddyfile
  fi
  grep -Fxq 'import /etc/caddy/mm-sites/*.caddy' /etc/caddy/Caddyfile || { echo 'Mescle o import no Caddyfile existente'; exit 1; }
  install -d -m755 /etc/caddy/mm-sites
  exit;;
engine)
  [[ $EUID == 0 && $(ps -p 1 -o comm=) == systemd && $2 != root ]]
  id "$2"
  umask 022
  apt-get update
  apt-get install -y docker.io docker-compose-v2 docker-buildx socat curl openssl python3 ca-certificates iptables git
  usermod -aG docker "$2"
  systemctl enable --now docker
  loginctl enable-linger "$2"
  if ! systemctl cat k3s.service >/dev/null 2>&1; then
    tmp=$(mktemp)
    trap 'rm -f "$tmp"' EXIT
    curl -fsSL https://get.k3s.io -o "$tmp"
    install -Dm644 assets/local.conf /etc/systemd/system/k3s.service.d/local.conf
    INSTALL_K3S_VERSION="${K3S_VERSION:-v1.37.3+k3s1}" sh "$tmp" server --docker --disable traefik --disable servicelb --write-kubeconfig-group docker --write-kubeconfig-mode 640
  fi
  systemctl enable --now k3s
  k3s kubectl get nodes
  exit;;
tools|arcane) [[ $EUID != 0 ]];;
*) exit 2;;
esac
base="$HOME/mm-local"
if git -C "$HOME" rev-parse --is-inside-work-tree >/dev/null 2>&1 || git -C "$base" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo 'Diretorio de deploy dentro de repositorio Git'; exit 1
fi
mkdir -p "$HOME/code" "$base/projects" "$base/arcane" "$HOME/.local/bin"
if [[ $1 == tools ]]; then
  for pair in "mm-local:$HOME/.local/bin/mm-local" "open-arcane:$base/open-arcane"; do
    src="assets/${pair%%:*}"; dst=${pair#*:}
    if [[ -e $dst ]] && ! cmp -s "$src" "$dst"; then echo "Revisar diferenças em $dst"; exit 1; fi
    [[ -e $dst ]] || install -m700 "$src" "$dst"
  done
  exit
fi
docker info >/dev/null
cd "$base/arcane"
image=ghcr.io/getarcaneapp/manager@sha256:b5cb7e1428f6a17a135c89374844c307daebba3029c366625e18723c15738f84
if [[ ! -e .env ]]; then
  if docker volume inspect arcane_arcane-data >/dev/null 2>&1 || [[ -e compose.yaml ]]; then echo 'Recupere a chave original do Arcane.'; exit 1; fi
  docker pull "$image"
  key=$(docker run --rm "$image" /app/arcane generate secret | grep '^ARCANE_ENCRYPTION_KEY=.')
  printf '%s\nARCANE_JWT_SECRET=%s\n' "$key" "$(openssl rand -hex 32)" >.env
fi
grep -q '^ARCANE_ENCRYPTION_KEY=.' .env && grep -q '^ARCANE_JWT_SECRET=.' .env || exit 1
if [[ ! -e compose.yaml ]]; then
cat >compose.yaml <<EOF
services:
  arcane:
    image: $image
    restart: unless-stopped
    ports: ["127.0.0.1:3552:3552"]
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - arcane-data:/app/data
      - "$HOME/code:$HOME/code"
      - "$base/projects:$base/projects"
    env_file: .env
    environment:
      ARCANE_APP_URL: https://arcane.dev.lojasmm.com.br
      ARCANE_PROJECTS_DIRECTORY: "$base/projects"
      PUID: "$(id -u)"
      PGID: "$(id -g)"
volumes:
  arcane-data:
EOF
fi
docker compose config -q
docker compose up -d
curl --retry 15 --retry-connrefused --retry-delay 2 -fsS -o /dev/null http://127.0.0.1:3552/
