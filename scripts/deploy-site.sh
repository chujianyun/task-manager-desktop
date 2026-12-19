#!/usr/bin/env bash
set -euo pipefail

# Task Manager Desktop 官网：releases.json 清单生成 + 安装包上传 OSS + 静态站部署
#
# 用法：
#   ./scripts/deploy-site.sh --dry-run          # 仅本地生成 website/releases.json 与 .deploy-stage，不上传
#   ./scripts/deploy-site.sh                    # 上传缺失的安装包到 OSS、生成清单并同步静态站
#   ./scripts/deploy-site.sh --sync-nginx       # 同时写入 8796 + 80(+443) Nginx 配置；无证书时自动 certbot 签发
#
# 安装包默认从 release/publish/ 读取（文件名必须带版本号，避免不同版本在 OSS 上互相覆盖）：
#   task-manager-desktop_<ver>_macos-arm64.dmg      npm run dist:mac-release 生成
#   task-manager-desktop_<ver>_macos-x64.dmg        npm run dist:mac-release 生成
#   task-manager-desktop_<ver>_windows-x64-setup.exe    GitHub Actions「Windows Release」生成
#   task-manager-desktop_<ver>_windows-arm64-setup.exe  GitHub Actions「Windows Release」生成
# 缺少的安装包在官网显示「暂未提供（构建中）」。
#
# 可选环境变量（不写入任何密码或私钥内容）：
#   DEPLOY_HOST     SSH 目标（默认 root@43.156.59.156）
#   DEPLOY_SSH_KEY  SSH 私钥路径（默认 ~/.ssh/id_ed25519）
#   DEPLOY_DIR      远端静态站目录（默认 /var/www/task-manager）
#   SITE_DOMAIN     域名（默认 task.wumingai.xyz）
#   SITE_PORT       独立应用端口（默认 8796；80/443 按域名反代，访问不带端口）
#   NGINX_CONF_PATH 远端 Nginx 配置（默认 /etc/nginx/conf.d/wuming-task.conf）
#   ARTIFACT_DIR    安装包目录（默认 release/publish）
#   OSS_BASE_URL    OSS 公开地址前缀（需与本机 PicGo 配置一致）

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

REMOTE_HOST="${DEPLOY_HOST:-root@43.156.59.156}"
SSH_KEY="${DEPLOY_SSH_KEY:-$HOME/.ssh/id_ed25519}"
REMOTE_DIR="${DEPLOY_DIR:-/var/www/task-manager}"
SITE_DOMAIN="${SITE_DOMAIN:-task.wumingai.xyz}"
SITE_PORT="${SITE_PORT:-8796}"
NGINX_CONF_PATH="${NGINX_CONF_PATH:-/etc/nginx/conf.d/wuming-task.conf}"
ARTIFACT_DIR="${ARTIFACT_DIR:-$ROOT_DIR/release/publish}"
STAGE_DIR="$ROOT_DIR/.deploy-stage"
WEBSITE_DIR="$ROOT_DIR/website"
OSS_BASE_URL="${OSS_BASE_URL:-https://mingmingruyue-hz.oss-cn-hangzhou.aliyuncs.com/2025}"
OSS_BASE_URL="${OSS_BASE_URL%/}"
PUBLIC_IP="${REMOTE_HOST#*@}"
SSH_OPTS=(-i "$SSH_KEY" -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=30 -o StrictHostKeyChecking=accept-new)
RSYNC_SSH="ssh -i $SSH_KEY -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=30 -o StrictHostKeyChecking=accept-new"

DRY_RUN=0
SYNC_NGINX=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --sync-nginx) SYNC_NGINX=1 ;;
    *) echo "Unknown argument: $arg" >&2; exit 1 ;;
  esac
done

VERSION="$(node -p "require('./package.json').version")"
TODAY="$(date +%Y-%m-%d)"
echo "==> Product: Task Manager Desktop | Version: v${VERSION}"

python3 scripts/build-site-pages.py

oss_sha256() {
  local tmp sha=""
  tmp="$(mktemp)"
  if curl --noproxy '*' -fsS --max-time 600 -o "$tmp" "$1" 2>/dev/null; then
    sha="$(shasum -a 256 "$tmp" | cut -d' ' -f1)"
  fi
  rm -f "$tmp"
  printf '%s' "$sha"
}

# 1. 先把安装包传到 OSS 并校验内容，再发布清单，避免官网拿到不可用的链接
if [[ "$DRY_RUN" -eq 0 ]]; then
  for f in "$ARTIFACT_DIR"/task-manager-desktop_"${VERSION}"_*; do
    [[ -f "$f" ]] || continue
    name="$(basename "$f")"
    url="${OSS_BASE_URL}/${name}"
    sha="$(shasum -a 256 "$f" | cut -d' ' -f1)"
    echo "==> OSS: ${name}"
    if [[ "$(oss_sha256 "$url")" != "$sha" ]]; then
      command -v picgo >/dev/null || { echo "ERROR: picgo CLI not found" >&2; exit 1; }
      picgo upload "$f"
      if [[ "$(oss_sha256 "$url")" != "$sha" ]]; then
        echo "ERROR: OSS package missing or SHA-256 mismatch after upload: $url" >&2
        exit 1
      fi
    fi
    echo "    ok ${url}"
  done
fi

# 2. 生成 releases.json（同版本重复部署保留原发布日期）
python3 - "$VERSION" "$TODAY" "$ARTIFACT_DIR" "$WEBSITE_DIR/releases.json" "$OSS_BASE_URL" <<'PY'
import hashlib, json, os, pathlib, sys

version, today, art_dir, manifest_path, oss = sys.argv[1:6]
prev = {}
if os.path.exists(manifest_path):
    prev = json.loads(pathlib.Path(manifest_path).read_text(encoding="utf-8"))
released_at = prev.get("releasedAt") if prev.get("version") == version else today

specs = [
    ("macos-arm64", "macOS（Apple 芯片）", "适用于 M1 / M2 / M3 / M4 等 Apple 芯片 Mac", "DMG", "macos-arm64.dmg"),
    ("macos-intel", "macOS（Intel 芯片）", "适用于 Intel 处理器 Mac", "DMG", "macos-x64.dmg"),
    ("windows-x64", "Windows 64 位（x64）", "适用于主流 Intel / AMD 处理器电脑", "EXE 安装包", "windows-x64-setup.exe"),
    ("windows-arm64", "Windows ARM64", "适用于高通骁龙 X、Surface Pro X 等设备", "EXE 安装包", "windows-arm64-setup.exe"),
]
artifacts = []
for art_id, label, subtitle, fmt, suffix in specs:
    filename = f"task-manager-desktop_{version}_{suffix}"
    path = os.path.join(art_dir, filename)
    item = {"id": art_id, "label": label, "subtitle": subtitle, "format": fmt, "filename": filename,
            "url": None, "sizeBytes": 0, "sizeText": "--", "sha256": None}
    if os.path.exists(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        size = os.path.getsize(path)
        item.update(url=f"{oss}/{filename}", sizeBytes=size, sizeText=f"{size / 1048576:.2f} MB", sha256=h.hexdigest())
    artifacts.append(item)

manifest = {"version": version, "releasedAt": released_at, "artifacts": artifacts}
pathlib.Path(manifest_path).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for a in artifacts:
    print(f"    {a['id']:<14} {a['sizeText']:>10}  {a['url'] or '暂未提供'}")
PY

# 3. 暂存静态站
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"
rsync -a --exclude '.DS_Store' "$WEBSITE_DIR/" "$STAGE_DIR/"

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "==> Dry run complete. Staged files in $STAGE_DIR"
  exit 0
fi

echo "==> Syncing static website to ${REMOTE_HOST}:${REMOTE_DIR} ..."
ssh "${SSH_OPTS[@]}" "$REMOTE_HOST" "mkdir -p '$REMOTE_DIR'"
rsync -az --delete --chmod=Du=rwx,Dg=rx,Do=rx,Fu=rw,Fg=r,Fo=r -e "$RSYNC_SSH" "$STAGE_DIR/" "${REMOTE_HOST}:${REMOTE_DIR}/"

if [[ "$SYNC_NGINX" -eq 1 ]]; then
  echo "==> Syncing Nginx ${SITE_PORT} + 80/443 config to ${NGINX_CONF_PATH} ..."
  ssh "${SSH_OPTS[@]}" "$REMOTE_HOST" bash -s -- "$SITE_DOMAIN" "$SITE_PORT" "$REMOTE_DIR" "$NGINX_CONF_PATH" <<'REMOTE'
set -euo pipefail
domain="$1"; port="$2"; root="$3"; conf="$4"

write_conf() {
  local with_ssl="$1"
  cat > "${conf}.new" <<EOF
# Task Manager 官网 (${domain})
# 由 task-manager-desktop/scripts/deploy-site.sh 生成，请勿手改。

map \$remote_addr \$wt_client_ip {
    127.0.0.1 \$http_x_real_ip;
    ::1       \$http_x_real_ip;
    default   \$remote_addr;
}

map \$http_x_forwarded_proto \$wt_forwarded_proto {
    ""      \$scheme;
    default \$http_x_forwarded_proto;
}

# 统一统计中台 wuming-admin
upstream wuming_task_stats {
    server 127.0.0.1:18800;
    keepalive 8;
}

server {
    listen ${port};
    listen [::]:${port};
    server_name ${domain} _;

    root ${root};
    index index.html;

    absolute_redirect off;
    port_in_redirect off;

    add_header Accept-CH "Sec-CH-UA-Platform-Version, Sec-CH-UA-Arch, Sec-CH-UA-Bitness" always;

    location = /index.html {
        add_header Cache-Control "no-cache";
        add_header Accept-CH "Sec-CH-UA-Platform-Version, Sec-CH-UA-Arch, Sec-CH-UA-Bitness" always;
    }

    location = /releases.json {
        add_header Cache-Control "no-cache";
    }

    # 下载计数：/d/v<版本>/<文件名> -> 统计中台记录后 302 到 OSS；统计不可用时回到下载区
    location ~ ^/d/v([^/]+)/([^/]+)\$ {
        proxy_pass http://wuming_task_stats;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host \$host;
        proxy_set_header X-Site-Id "task";
        proxy_set_header X-Real-IP \$wt_client_ip;
        proxy_set_header X-Forwarded-Proto \$wt_forwarded_proto;
        proxy_connect_timeout 2s;
        proxy_read_timeout 5s;
        proxy_intercept_errors on;
        error_page 500 502 503 504 = @wt_fallback;
    }

    location @wt_fallback {
        return 302 /#downloads;
    }

    location /api/ {
        proxy_pass http://wuming_task_stats;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host \$host;
        proxy_set_header X-Site-Id "task";
        proxy_set_header X-Real-IP \$wt_client_ip;
        proxy_set_header X-Forwarded-Proto \$wt_forwarded_proto;
        client_max_body_size 64k;
    }

    # 给搜索引擎和 AI 读取的文件：声明 UTF-8，缺失时返回 404 而不是首页
    location ~ ^/(robots\.txt|sitemap\.xml|llms\.txt)\$ {
        charset utf-8;
        try_files \$uri =404;
    }

    location / {
        try_files \$uri \$uri/ /index.html;
    }
}

server {
    listen 80;
    listen [::]:80;
    server_name ${domain};

    include /etc/nginx/snippets/acme-challenge.conf;

    location / {
EOF
  if [[ "$with_ssl" == "1" ]]; then
    cat >> "${conf}.new" <<EOF
        return 301 https://\$host\$request_uri;
    }
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name ${domain};

    ssl_certificate /etc/letsencrypt/live/${domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${domain}/privkey.pem;
    include /etc/nginx/snippets/ssl-common.conf;

    location / {
        proxy_pass http://127.0.0.1:${port};
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF
  else
    cat >> "${conf}.new" <<EOF
        proxy_pass http://127.0.0.1:${port};
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF
  fi
  [[ -f "$conf" ]] && cp -f "$conf" "${conf}.bak"
  mv -f "${conf}.new" "$conf"
  if ! nginx -t; then
    [[ -f "${conf}.bak" ]] && cp -f "${conf}.bak" "$conf" || rm -f "$conf"
    exit 1
  fi
  systemctl reload nginx
}

if [[ -s "/etc/letsencrypt/live/${domain}/fullchain.pem" ]]; then
  write_conf 1
else
  write_conf 0
  mkdir -p /var/www/certbot
  echo "  -> issuing certificate for ${domain} via webroot ..."
  certbot certonly --webroot -w /var/www/certbot -d "$domain" --key-type ecdsa \
    --non-interactive --agree-tos --register-unsafely-without-email --keep-until-expiring
  write_conf 1
fi
echo "  -> nginx ok"
REMOTE
fi

echo "==> Verifying https://${SITE_DOMAIN}/ (resolved to ${PUBLIC_IP}) ..."
R=(--noproxy '*' -fsS --resolve "${SITE_DOMAIN}:443:${PUBLIC_IP}" --resolve "${SITE_DOMAIN}:80:${PUBLIC_IP}")
curl "${R[@]}" -o /dev/null -w "  / -> %{http_code}\n" "https://${SITE_DOMAIN}/"
curl "${R[@]}" -o /dev/null -w "  /releases.json -> %{http_code}\n" "https://${SITE_DOMAIN}/releases.json"
curl "${R[@]}" -o /dev/null -w "  /docs/ -> %{http_code}\n" "https://${SITE_DOMAIN}/docs/"
curl "${R[@]}" -o /dev/null -w "  /releases/ -> %{http_code}\n" "https://${SITE_DOMAIN}/releases/"
curl "${R[@]}" -o /dev/null -w "  /api/releases -> %{http_code}\n" "https://${SITE_DOMAIN}/api/releases"
curl --noproxy '*' -sS -o /dev/null -w "  http:// -> %{http_code} %{redirect_url}\n" --resolve "${SITE_DOMAIN}:80:${PUBLIC_IP}" "http://${SITE_DOMAIN}/"
echo "==> Deployed Task Manager v${VERSION} to https://${SITE_DOMAIN}/ (port ${SITE_PORT}, dir ${REMOTE_DIR})"
