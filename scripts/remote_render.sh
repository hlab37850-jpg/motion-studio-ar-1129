#!/data/data/com.termux/files/usr/bin/bash
# تشغيل الرندر على GitHub Actions من Termux ثم تنزيل الفيديو من Release. الاستخدام:
#   bash scripts/remote_render.sh tutorial [preview]          # الفيديو التعليمي (61 ث)
#   bash scripts/remote_render.sh "مشهد1|مشهد2" [ثواني] [preview]   # نص مخصص
set -euo pipefail
if [ "${1:-}" = "tutorial" ]; then
  SCENE=tutorial; TEXT=""; DUR=61; PREV="${2:-false}"
else
  SCENE=hook; TEXT="${1:?النص مطلوب}"; DUR="${2:-40}"; PREV="${3:-false}"
fi
[ "$PREV" = "preview" ] && PREV=true
for i in 1 2 3 4 5 6; do
  if gh workflow run render.yml -f scene="$SCENE" -f text="$TEXT" -f duration="$DUR" -f preview="$PREV"; then break; fi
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
  cp out/video_share.mp4 "$HOME/storage/downloads/motion_${SCENE}.mp4"
  echo "نُسخ إلى التنزيلات: motion_${SCENE}.mp4 (النسخة الأصغر). النسخة الأصلية: out/video.mp4"
fi
