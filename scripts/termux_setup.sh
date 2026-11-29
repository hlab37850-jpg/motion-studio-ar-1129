#!/data/data/com.termux/files/usr/bin/bash
# تجهيز Termux: تحليل/تحقق محليًا، والرندر على GitHub Actions (Chromium غير متاح هنا).
set -e
pkg update -y
pkg install -y python ffmpeg git gh
pip install pillow
echo "تم. شغّل: python -m engine.cli analyze projects/NAME | validate | brief"
echo "للرندر: scripts/remote_render.sh projects/NAME   (يتطلب: gh auth login)"
