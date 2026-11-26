#!/data/data/com.termux/files/usr/bin/bash
# تشغيل الرندر على GitHub Actions من Termux ثم تنزيل الفيديو. الاستخدام:
#   bash scripts/remote_render.sh "النص العربي" [المدة بالثواني] [preview]
set -euo pipefail
TEXT="${1:?النص مطلوب}"; DUR="${2:-6}"; PREV="${3:-false}"
[ "$PREV" = "preview" ] && PREV=true
gh workflow run render.yml -f text="$TEXT" -f duration="$DUR" -f preview="$PREV"
sleep 10
RUN="$(gh run list --workflow=render.yml --limit 1 --json databaseId -q '.[0].databaseId')"
gh run watch "$RUN" --exit-status
mkdir -p out && gh run download "$RUN" -D out/
echo "الفيديو في: out/"; ls -R out | head
