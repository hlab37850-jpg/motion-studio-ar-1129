#!/data/data/com.termux/files/usr/bin/bash
# تشغيل الرندر على GitHub Actions من Termux ثم تنزيل الفيديو من Release. الاستخدام:
#   bash scripts/remote_render.sh "مشهد1|مشهد2|..." [المدة بالثواني] [preview]
set -euo pipefail
TEXT="${1:?النص مطلوب}"; DUR="${2:-40}"; PREV="${3:-false}"
[ "$PREV" = "preview" ] && PREV=true
for i in 1 2 3 4 5 6; do
  if gh workflow run render.yml -f text="$TEXT" -f duration="$DUR" -f preview="$PREV"; then break; fi
  echo "إعادة المحاولة بعد 15 ثانية ($i/6)..."; sleep 15
  [ "$i" = 6 ] && { echo "فشل تشغيل الـ workflow"; exit 1; }
done
sleep 12
RUN="$(gh run list --workflow=render.yml --event=workflow_dispatch --limit 1 --json databaseId -q '.[0].databaseId')"
echo "رقم التشغيل: $RUN"
gh run watch "$RUN" --exit-status
rm -rf out && mkdir -p out
gh release download "render-$RUN" -D out/
ls -la out
if [ -d "$HOME/storage/downloads" ]; then
  cp out/video_share.mp4 "$HOME/storage/downloads/motion_demo.mp4"
  echo "نُسخ إلى التنزيلات: motion_demo.mp4 (النسخة الأصغر). النسخة الأصلية: out/video.mp4"
fi
