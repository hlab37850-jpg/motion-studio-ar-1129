# Motion Engine

محرك موشن جرافيك مجاني يرندر فيديو عمودي 1080×1920 / 30fps من نص عربي (RTL). **الحالة الحالية: M1 فقط** (نواة Timeline + رندر حتمي + مشهد Hook واحد). المراحل M2–M7 غير منفّذة بعد.

## ماذا يعمل الآن
- Timeline: easings، فيزياء spring حقيقية، keyframes، stagger/sequence.
- رندر Chromium حتمي مع motion blur (4 إطارات فرعية، shutter 180°)، grain/dither بـ seed، ترميز x264 (CRF16, yuv420p, bt709).
- رندر متوازٍ بتقسيم الإطارات إلى chunks ثم دمجها.
- مشهد Hook: بطاقة زجاجية، كلمات بـ spring، خلفية parallax، كاميرا بطيئة.
- 8 اختبارات وحدة (منها فحص تباين AAA ≥ 7:1 للنص على البطاقة).

## ما لم يُنفَّذ بعد (صراحةً)
Bloom بمرحلتين، Chromatic Aberration، الصوت وduck وLUFS، whisper والمزامنة وKaraoke، الثيمات السبع الأخرى، المكتبة والقوالب والانتقالات، Planner، verify.py الكامل، الاختبارات الذهبية.

## على Termux (تحكّم وتجهيز) — الرندر الكامل على GitHub
Playwright/Chromium غير مدعومين رسميًا على Termux، لذلك: Termux للتحرير والرفع وتشغيل الرندر عن بُعد، وActions للرندر.
```bash
termux-setup-storage
cp ~/storage/downloads/motion-engine.zip ~ && cd ~ && unzip motion-engine.zip && cd motion-engine
bash scripts/termux_setup.sh
bash scripts/publish_termux.sh motion-engine --private     # أو --public
bash scripts/remote_render.sh "مرحبًا بكم في عالم الموشن" 6   # يرندر على Actions وينزّل الفيديو إلى out/
```

## على جهاز قوي (Linux/Mac/WSL)
```bash
pip install -r requirements.txt && python -m playwright install --with-deps chromium
python -m unittest discover -s tests -v
python -m motion_engine --text "مرحبًا بكم في عالم الموشن" --duration 6 --workers 0 --out out/demo.mp4
python -m motion_engine --text "..." --preview --out out/preview.mp4   # نصف الدقة، أسرع
```
خيارات: `--aspect 16:9|1:1`، `--audio file.wav` (يتبع طول الصوت)، `--subframes N`، `--seed`.

## الخطوط
ضع Cairo/Tajawal/IBM Plex Sans Arabic (OFL) في `fonts/` وحدّث LICENSES.md.
