#!/data/data/com.termux/files/usr/bin/bash
# تشغيل الرندر على GitHub Actions من Termux ثم تنزيل الفيديو. الاستخدام:
#   bash scripts/remote_render.sh "مشهد1|مشهد2|..." [المدة بالثواني] [preview]
set -euo pipefail
TEXT="${1:?النص مطلوب}"; DUR="${2:-40}"; PREV="${3:-false}"
[ "$PREV" = "preview" ] && PREV=true
# 404 مباشرة بعد الرفع = GitHub لم يفهرس الـ workflow بعد؛ نعيد المحاولة
for i in 1 2 3 4 5 6; do
  if gh workflow run render.yml -f text="$TEXT" -f duration="$DUR" -f preview="$PREV"; then break; fi
  echo "إعادة المحاولة بعد 15 ثانية ($i/6)..."; sleep 15
  [ "$i" = 6 ] && { echo "فشل تشغيل الـ workflow"; exit 1; }
done
sleep 12
RUN="$(gh run list --workflow=render.yml --event=workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId')"
echo "رقم التشغيل: $RUN  (https://github.com/$(gh repo view --json nameWithOwner -q .nameWithOwner)/actions/runs/$RUN)"
gh run watch "$RUN" --exit-status
rm -rf out && mkdir -p out && gh run download "$RUN" -D out/
V="$(find out -name 'video.mp4' | head -1)"
echo "الفيديو: $V"
[ -d "$HOME/storage/downloads" ] && cp "$V" "$HOME/storage/downloads/motion_demo.mp4" && echo "نُسخ إلى التنزيلات: motion_demo.mp4"
