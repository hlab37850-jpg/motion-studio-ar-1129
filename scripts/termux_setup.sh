#!/data/data/com.termux/files/usr/bin/bash
# تجهيز Termux: أدوات Git/GitHub + Python + ffmpeg (للتخطيط والتحقق والمعاينة المبسّطة).
# ملاحظة: الرندر الكامل (Chromium/Playwright) يُشغَّل على GitHub Actions، لا على Termux.
set -e
pkg update -y && pkg upgrade -y
pkg install -y git gh python python-numpy ffmpeg unzip
pkg install -y python-pillow || pip install pillow
pip install pyyaml
echo "تم. تحقق: " && python --version && ffmpeg -version | head -1 && gh auth status
