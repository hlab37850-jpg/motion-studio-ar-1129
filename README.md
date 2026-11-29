# Motion Engine — محرك موشن جرافيك عربي (RTL) مجاني

يحوّل **تعليقًا صوتيًا + نص + لقطات + شعار** إلى فيديو موشن جرافيك احترافي (حركة، ترجمة متزامنة، انتقالات، تصاميم) عبر **سيناريو مرئي JSON** يكتبه أي ذكاء اصطناعي بإرشاد `DIRECTOR.md`، ثم يُرندر على **GitHub Actions مجانًا**. بلا أي خدمة سحابية مدفوعة.

```
voice.wav + script.txt + assets/  ──►  [الذكاء الاصطناعي + DIRECTOR.md]  ──►  storyboard.json
                                                                                     │
        validate ─► preview (لقطات + فحص التخطيط) ─► render (Chromium+FFmpeg) ─► verify ─► video.mp4
```

## لماذا هذا التصميم؟
- **المحرك يملك الجودة، والذكاء الاصطناعي يملك الفكرة.** الحركة والترجمة والخطوط والـRTL والخلفية والثيمات كلها في مكتبة ثابتة (`runtime/`)؛ الذكاء يختار ويرتّب فقط. نتيجة أكثر ثباتًا من كتابة كود جديد لكل فيديو.
- **حلقة تصحيح ذاتي:** `validate` يعطي أخطاء مفهومة بالعربية، و`preview` يعطي لقطات وملاحظات تخطيط (خروج من الإطار، تداخل مع العنوان/الترجمة)، فيستطيع الذكاء أن يرى ويُصلح قبل الرندر.
- **حتمي:** كل إطار دالة في الزمن `f(t)` — نفس المدخلات تعطي نفس الفيديو.
- **توقيت من الصوت نفسه** (فترات الصمت بين الأسطر) لا يدويًا.

## البدء السريع

### الطريقة 1 — على GitHub (مُوصى بها)
```bash
gh repo create motion-engine --public --source=. --push     # أو ادفع المجلد لمستودعك
mkdir -p projects/my-video/assets
# ضع voice.wav و script.txt (سطر لكل جملة) و(اختياري) assets/
python -m engine.cli analyze projects/my-video              # للتأكد من التوقيت محليًا
python -m engine.cli brief   projects/my-video              # يولّد build/BRIEF.md → الصقه في أي مساعد ذكاء اصطناعي
# احفظ ما يكتبه المساعد كـ projects/my-video/storyboard.json ثم:
git add -A && git commit -m "video" && git push
```
Actions ← **Render video** ← يشغَّل تلقائيًا عند الدفع (أو يدويًا مع اختيار المشروع). تنزّل `video.mp4` من **Artifacts**؛ كما يرفع `preview/sheet.jpg` وتقرير التحقق ليراها الذكاء الاصطناعي ويصلح.

### الطريقة 2 — محليًا (Linux/macOS/Windows مع Python 3.10+ وFFmpeg)
```bash
pip install -r requirements.txt && python -m playwright install chromium
python -m engine.cli all projects/ai-android-intro --workers 4
```

### Termux (أندرويد)
`scripts/termux_setup.sh` يثبّت Python وFFmpeg وgit وgh. **Playwright/Chromium لا يعملان على Termux**، لذا على الهاتف: `analyze` و`brief` و`validate` محليًا، ثم الرندر على GitHub بـ `scripts/remote_render.sh projects/my-video` (يدفع ويشغّل Action وينزّل النتيجة). *هذا المسار لم يُختبر على جهاز حقيقي.*

## الصوت التلقائي (Supertonic)
لا تحتاج تسجيل صوت: أضف في `storyboard.json` داخل `meta`:
```json
"tts": {"voice": "M5"}
```
وادفع المشروع بدون `voice.wav`؛ يولّد Action الصوت (نموذج Supertonic 3 المحلي، العربية مدعومة) ثم يرندر الفيديو، والتوقيت **دقيق** لأن كل سطر يُولَّد منفردًا. الأصوات: `M1..M5` و`F1..F5`. محليًا: `pip install supertonic && python -m engine.cli tts projects/NAME --voice F5`. **جودة النطق العربي (وهل يفيد التشكيل: `--diacritics keep|strip`) تُسمَع ولا تُفترض: استمع لـ `voice.wav` قبل النشر.** لم يُختبر التوليد بالنموذج الحقيقي ضمن هذا التطوير (اختُبر خط الأنابيب ببديل وهمي).

## الأوامر
| أمر | عمله |
|---|---|
| `init NAME` | هيكل مشروع جديد |
| `tts P [--voice F5]` | يولّد voice.wav بـ Supertonic + timing.json دقيق |
| `analyze P` | توقيت كل سطر من الصوت + درجة الثقة |
| `plan P --audio voice.wav` | مسودة آلية (أيقونة لكل جملة) تضمن أن المشروع يُرندر |
| `brief P` | ملف مهمة كامل للصقه في أي مساعد (يتضمن الدليل والتوقيت والأصول) |
| `validate P` | فحص بنيوي بالعربية (أسطر غير مغطاة، cue/أيقونة/ملف خاطئ…) |
| `preview P` | لقطات لكل مشهد + `sheet.jpg` + فحص التخطيط |
| `render P` | رندر كامل (`--scale 0.5` للمعاينة، `--workers N` للتوازي) |
| `verify P` | مدة=الصوت، الأبعاد، الإطارات، وجود الصوت، لقطات غير فارغة |
| `all P` | validate ← render ← verify |

## البنية
```
DIRECTOR.md          دليل التوجيه للذكاء الاصطناعي (القلب)
docs/STORYBOARD.md   مرجع العناصر والقوالب والـcues
runtime/             مشغّل المشاهد (HTML/JS): عناصر، قوالب، خلفية، ترجمة، فحص التخطيط
engine/              Python: تحليل الصوت، التحقق، المعاينة، الرندر، التحقق من الناتج
themes/              midnight · daylight · sunset
projects/            أمثلة ومشاريعك
.github/workflows/   render.yml (رندر) · ci.yml (اختبارات)
tests/               اختبارات آلية
```

## ما يدعمه الآن
- صيغ: 9:16 · 16:9 · 1:1 — ثيمات: 3 (+ ألوان/خط مخصص) — 24 عنصرًا و10 قوالب و38 أيقونة.
- ترجمة كلمة بكلمة (تقريبية)، عنوان لكل فكرة، خلفية متحركة بلون يتبع المشهد.
- صور المستخدم داخل إطار جوال/متصفح مع تكبير تدريجي وتمييز مناطق، وشعار كعلامة مائية ومشهد ختامي.

## حدود معروفة (بصدق)
- **توقيت الكلمات تقريبي** (موزّع حسب الطول)، أما حدود الأسطر فمن الصوت. لا توجد محاذاة صوتية دقيقة بعد (مرشّح لاحق: Whisper/Vosk محلي).
- يفترض أن بين الأسطر **وقفة صمت واضحة**؛ إن لم توجد يعيد `analyze` تقديرًا منخفض الثقة ويطلب `timing.json` يدويًا.
- الخط الافتراضي: Noto Sans Arabic إن توفر (يثبّته Action)، وإلا DejaVu Sans (أقل جمالًا). يمكنك وضع Cairo/Tajawal (OFL) في `assets/fonts/`.
- في 16:9 و1:1 تُعرض المنصة المركزية بحجم أصغر (تصاميم الجوال أولًا).
- لم تُجرَّب الـworkflows على خوادم GitHub الفعلية ضمن هذا التطوير؛ جُرّب المحرك والاختبارات محليًا فقط.

الرخصة: MIT — انظر `LICENSE` و`LICENSES.md` للمكونات المستخدمة.
