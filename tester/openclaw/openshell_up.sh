#!/usr/bin/env bash
# Bring up NVIDIA OpenShell 0.1.12 (Docker driver) in the Claude cloud workspace, without systemd.
# Verified 19 Dec 2026: gateway connected, sandbox Ready, push to github.com DENIED in the OpenShell log,
# write to /home/sandbox (owned by the sandbox user, not in read_write) refused by Landlock.
# Network: quay.io must be allowed (supervisor image). nvcr.io is not needed: the base image is built locally.
# Usage: bash tester/openclaw/openshell_up.sh [sandbox-name]
set -euo pipefail
NAME="${1:-rg}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DL=/root/os-dl; OS=/opt/oshell; BASE=/root/os-base
export PATH="$OS/usr/bin:$PATH" OPENSHELL_LOCAL_TLS_DIR=/root/.local/state/openshell/tls

# 1. Docker daemon (stops when the session idles)
# After the workspace sleeps, /var/run/docker/containerd/containerd.pid can name a pid that now belongs to another
# process; dockerd then waits for a containerd that is not there and gives up ("timeout waiting for containerd").
CPID=/var/run/docker/containerd/containerd.pid
if [ -f "$CPID" ] && ! ps -p "$(cat "$CPID")" -o comm= 2>/dev/null | grep -q containerd; then rm -f "$CPID"; fi
docker info >/dev/null 2>&1 || { setsid nohup dockerd </dev/null >/tmp/dockerd.log 2>&1 & for i in $(seq 90); do docker info >/dev/null 2>&1 && break; sleep 1; done; }
docker info >/dev/null 2>&1 || { echo "FAIL: dockerd did not start (see /tmp/dockerd.log)"; exit 1; }

# 2. OpenShell 0.1.12 from the official GitHub release, checksum-verified, unpacked without maintainer scripts
if [ ! -x "$OS/usr/bin/openshell" ]; then
  mkdir -p "$DL"; R=https://github.com/NVIDIA/OpenShell/releases/download/v0.1.12
  curl -sSfL -o "$DL/sums.txt" "$R/openshell-checksums-sha256.txt"
  curl -sSfL -o "$DL/openshell_0.1.12-1_amd64.deb" "$R/openshell_0.1.12-1_amd64.deb"
  (cd "$DL" && grep ' openshell_0.1.12-1_amd64.deb$' sums.txt | sha256sum -c -)
  mkdir -p "$OS" && dpkg -x "$DL/openshell_0.1.12-1_amd64.deb" "$OS"
fi
[ -e /usr/libexec/openshell ] || ln -s "$OS/usr/libexec/openshell" /usr/libexec/openshell

# 3. Gateway in the foreground process tree (no systemd user bus here)
if ! openshell status 2>/dev/null | grep -q Connected; then
  [ -f "$OPENSHELL_LOCAL_TLS_DIR/ca.crt" ] || openshell-gateway generate-certs --output-dir "$OPENSHELL_LOCAL_TLS_DIR" --server-san host.openshell.internal
  mkdir -p /root/.local/state/openshell/gateway /root/.config/openshell
  # Egress: the workspace only allows HTTPS through its own proxy, by host name, with its own CA.
  # The supervisor runs in host network mode and chains approved TLS through that proxy (CONNECT by hostname).
  printf '[openshell]\nversion = 2\n\n[openshell.drivers.docker]\nsupervisor_network_mode = "host"\nhttps_proxy = "%s"\nproxy_ca_bundle = "/root/.ccr/ca-bundle.crt"\nproxy_connect_by_hostname = true\n' "${HTTPS_PROXY%/}" > /root/.config/openshell/gateway.toml
  (cd /root/.local/state/openshell/gateway && setsid nohup openshell-gateway --config /root/.config/openshell/gateway.toml --compute-driver docker --log-level info </dev/null >/tmp/osgw.log 2>&1 &)
  for i in $(seq 30); do sleep 1; openshell gateway add https://127.0.0.1:17670 --local --name openshell >/dev/null 2>&1 && break; done
  openshell status | grep -q Connected || { echo "FAIL: gateway not connected (see /tmp/osgw.log)"; exit 1; }
fi

# 4. Local Ubuntu 24.04 base image (same release as the workspace; replaces nvcr.io/nvidia/base/ubuntu:24.04)
if ! docker image inspect clawmora/sandbox-base:2 >/dev/null 2>&1; then
  mkdir -p "$BASE"; cp "$HERE/sandbox-base.Dockerfile" "$BASE/Dockerfile"
  # system paths + the workspace's Python 3.13 with the engine's packages (skia, numpy, cv2, soundfile) + fonts
  (cd / && tar --exclude='usr/lib/node_modules' --exclude='usr/lib/jvm' -cf "$BASE/rootfs.tar" usr/bin usr/sbin usr/lib usr/lib64 etc bin lib lib64 sbin \
     usr/local/bin/python3.13 usr/local/bin/python3 usr/local/lib/python3.13 usr/share/fonts usr/share/fontconfig $(cd / && ls -d usr/local/lib/libpython* 2>/dev/null) 2>/dev/null || true)
  docker build --network none -t clawmora/sandbox-base:2 "$BASE"
fi

# 5. Sandbox with the policy
openshell sandbox get "$NAME" >/dev/null 2>&1 || openshell sandbox create --name "$NAME" --from clawmora/sandbox-base:2 \
  --policy "$HERE/policy.yaml" --no-tty --no-auto-providers --detach
# 6. Anthropic provider (key never enters the sandbox: the workload sees a placeholder, the supervisor injects it for api.anthropic.com only)
openshell provider profile import -f "$HERE/anthropic-profile.yaml" --global >/dev/null 2>&1 || true
openshell provider get anthropic >/dev/null 2>&1 || ANTHROPIC_API_KEY="$(cat /root/.config/anthropic_key)" openshell provider create --name anthropic --type anthropic --credential ANTHROPIC_API_KEY
openshell sandbox list
