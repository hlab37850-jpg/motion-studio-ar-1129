#!/data/data/com.termux/files/usr/bin/bash
# إنشاء مستودع GitHub جديد من داخل مجلد المشروع ورفعه. الاستخدام:
#   bash scripts/publish_termux.sh [اسم-المستودع] [--private|--public]
set -euo pipefail
REPO="${1:-motion-engine}"
VIS="${2:---private}"
gh auth status
LOGIN="$(gh api user -q .login)"
git config user.name  >/dev/null || git config --global user.name  "$LOGIN"
git config user.email >/dev/null || git config --global user.email "$(gh api user -q .id)+${LOGIN}@users.noreply.github.com"
[ -d .git ] || git init -b main
git add -A
git commit -m "Motion Engine: M1 core (timeline, deterministic renderer, hook scene, CI)" || true
gh repo create "$REPO" "$VIS" --source=. --remote=origin --push
echo "تم الرفع: https://github.com/${LOGIN}/${REPO}"
