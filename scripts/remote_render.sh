#!/usr/bin/env bash
# يدفع المشروع ويشغّل Action الرندر وينزّل النتيجة (preview + video + report). يتطلب gh مسجّلًا.
set -euo pipefail
P="${1:?usage: remote_render.sh projects/NAME}"
git add -A "$P" && (git commit -m "render $P" || true)
git push
gh workflow run render.yml -f project="$P"
sleep 6
RUN=$(gh run list --workflow render.yml --limit 1 --json databaseId -q '.[0].databaseId')
gh run watch "$RUN" --exit-status || echo "⚠️ فشل/تحذير: راجع المعاينة المنزّلة"
mkdir -p "$P/out" && gh run download "$RUN" -D "$P/out"
echo "تم التنزيل إلى $P/out"
