#!/usr/bin/env bash
# No changes to host DNS, local Wi-Fi, or existing Pi-hole instances.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo 'Docker is required for this isolated lab.'; exit 1; }
suffix="$$"
net="pihome-ci-$suffix"
up="pihome-upstream-$suffix"
export PIHOLE_CI_CONTAINER="pihome-ftl-$suffix"
export PIHOLE_CI_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
net_owned=0
up_owned=0
ftl_owned=0
cleanup() {
  rc=$?
  if [[ $ftl_owned == 1 ]]; then
    if [[ $rc != 0 ]]; then
      # Do not dump container environment or credentials.
      docker logs --tail 60 "$PIHOLE_CI_CONTAINER" 2>&1 | sed "s/$PIHOLE_CI_PASSWORD/[REDACTED]/g" || true
    fi
    docker rm -f "$PIHOLE_CI_CONTAINER" >/dev/null 2>&1 || true
  fi
  if [[ $up_owned == 1 ]]; then docker rm -f "$up" >/dev/null 2>&1 || true; fi
  if [[ $net_owned == 1 ]]; then docker network rm "$net" >/dev/null 2>&1 || true; fi
  exit "$rc"
}
trap cleanup EXIT
docker pull python:3.12-alpine
docker pull pihole/pihole:latest
docker image inspect --format '{{index .RepoDigests 0}}' pihole/pihole:latest
docker network create "$net" >/dev/null
net_owned=1
docker create --name "$up" --network "$net" \
  -v "$PWD/integration:/app:ro" python:3.12-alpine python /app/upstream.py >/dev/null
up_owned=1
docker start "$up" >/dev/null
upstream=$(docker inspect --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$up")
[[ -n $upstream ]]
docker create --name "$PIHOLE_CI_CONTAINER" --network "$net" \
  -p 127.0.0.1:1053:53/udp -p 127.0.0.1:1053:53/tcp -p 127.0.0.1:18081:80/tcp \
  -e FTLCONF_dns_listeningMode=ALL \
  -e "FTLCONF_dns_upstreams=$upstream" \
  -e FTLCONF_dns_dnssec=false -e FTLCONF_dns_blocking_mode=NULL \
  -e "FTLCONF_webserver_api_password=$PIHOLE_CI_PASSWORD" \
  pihole/pihole:latest >/dev/null
ftl_owned=1
docker start "$PIHOLE_CI_CONTAINER" >/dev/null
python3 integration/verify.py
