# مرجع السيناريو المرئي (storyboard.json)

## البنية العليا

```json
{ "meta": {...}, "audio": "voice.wav", "script": "script.txt" | ["سطر","سطر"],
  "timing": [[0,3.2],...],            // اختياري: يتجاوز تحليل الصوت (أو ملف timing.json)
  "captions": {"mode":"karaoke|line|off", "diacritics": false},
  "audio_mix": {"music":"assets/music.mp3", "music_gain":0.18,
                "duck_ratio":8, "sfx":[{"src":"assets/whoosh.wav","at":2.5,"gain":0.7}]},
  "scenes": [ ... ] }
```

`meta`: `title`, `format` (`9:16` | `16:9` | `1:1`), `theme` (`midnight`|`daylight`|`sunset` أو ملف في `themes/`), `lang` (`ar` افتراضي؛ `ar/fa/he/ur` ⇒ RTL), `dir` (تجاوز), `fps` (30), `colors` (تجاوز ألوان الثيم)، `font` (تجاوز خط الثيم)، `logo` `{src, corner: tl|tr|bl|br, size, opacity}`.

`meta.tts` — توليد الصوت تلقائيًا بنموذج **Supertonic 3** (محلي، يدعم العربية `ar`):
```json
"tts": {"engine":"supertonic","voice":"M5","speed":1.0,"steps":8,"gap":1.0,"lead":0.4,"tail":0.8,"diacritics":"keep","ellipsis":"comma"}
```
`voice`: `M1..M5` (رجال) · `F1..F5` (نساء) · `speed` 0.7–2.0 · `steps` 5–12 (الجودة) · `gap` وقفة بين الأسطر (ث) · `diacritics`: `keep|strip` (إرسال التشكيل للنموذج أو حذفه) · `ellipsis`: `comma` يحوّل «...» إلى «،» · `regenerate:true` يعيد التوليد ولو وُجد الصوت. كل سطر يُولَّد وحده فيكون التوقيت **دقيقًا** (يُكتب في `timing.json`). الأمر: `python -m engine.cli tts projects/NAME [--voice F5]`. عند وجود `meta.tts` وغياب ملف الصوت يولّده Action تلقائيًا.

الخطوط: ضع `assets/fonts/X.ttf` فيُسجَّل تلقائيًا باسم `X`؛ ثم `"meta":{"font":"'X','DejaVu Sans',sans-serif"}`.

## مزج الصوت (اختياري)

ضع موسيقى ومؤثرات صوتية مرخّصة داخل مجلد المشروع، ثم أضف `audio_mix`:
- `music`: مسار الموسيقى (اختياري).
- `music_gain`: مستوى الموسيقى من 0 إلى 2 (الافتراضي 0.18).
- `duck_ratio`: خفض الموسيقى تلقائيًا أثناء التعليق الصوتي، من 1 إلى 20 (الافتراضي 8).
- `duck_attack_ms` و`duck_release_ms`: سرعة خفض الموسيقى وعودتها.
- `sfx`: قائمة مؤثرات `{src, at, gain}`؛ `at` يقبل الثواني أو cue مثل `L3` أو `W3.2` (ترقيم الكلمات يبدأ من صفر)، و`gain` من 0 إلى 2. حدود الأسطر مصدرها `timing.json`، أما حدود الكلمات فتبقى تقديرية حسب طول الكلمة ما لم تتوفر محاذاة خارجية.
يُرفض المسار خارج مجلد المشروع أو الملف المفقود. يتطلب المزج وجود تعليق صوتي. لا يضيف المحرك موسيقى تلقائيًا ولا يضمّن أصولًا محمية بحقوق نشر.

## المشهد

| حقل | معنى |
|---|---|
| `id` | اسم فريد (يظهر في الأخطاء) |
| `lines` | `[a]` أو `[a,b]` — أرقام الأسطر (تبدأ من 1) |
| `kind` | قالب جاهز (قسم القوالب) |
| `elements` | عناصر إضافية/بديلة |
| `headline` / `headlines` / `headline:false` | عنوان قصير، أو قائمة `{text, at}`، أو إخفاؤه |
| `accent` | لون توهج الخلفية `c1..c4` أو hex |
| `camera` | حركة كاميرا اختيارية: `from` و`to` يحتويان `x`,`y` (±120px) و`zoom` (0.8–1.5)، و`easing`: `io` أو `linear` |
| `pre` (0.35) / `overlap` (0.3) | تقدّم البداية وتداخل الانتقال |

## حقول مشتركة لكل عنصر

`type` · `x`,`y` (من مركز الأب؛ للمشهد: مركز المنصة 1080×1000) · `scale` · `rot` (درجات) · `opacity` · `at` (cue الدخول، الافتراضي `S`) · `delay` · `dur` · `in` · `until` (cue الخروج) · `out` · `outDur` · `loop`.

- **in**: `none fade pop elastic zoom slide-up slide-down slide-left slide-right spin type draw`
- **out**: `fade slide-up slide-down slide-left slide-right shrink none`
- **loop**: اسم أو كائن: `float{amp,speed}` `pulse{amp,speed}` `spin{speed}` `wiggle{amp,speed}` `orbit{r,speed,phase,squash}`
- الألوان: رموز الثيم `c1 c2 c3 c4 tx mu ink bg1 bg2 bg3 card1 card2` أو `#hex`.

## العناصر

| النوع | خصائص |
|---|---|
| `text` | `text` `size`(56) `color` `weight` `w`(عرض الالتفاف) `align` `dir` `mono` `bg` `bgAlpha` `pad` `radius` `border`؛ مع `"in":"type"` و`cps` |
| `icon` | `name` `size`(120) `color` `bg`(`circle`\|`card`) `pad` `radius` `stroke` |
| `shape` | `shape`(`rect`\|`circle`) `w` `h` `radius` `fill` `border` `bw` `dashed` `shadow` |
| `glow` | `size` `color` `strength` |
| `card` | `w` `h` `radius` `fill` `border` `children[]` |
| `phone` | `screenBg` `children[]` — المركز = مركز الشاشة (368×768)، الحجم الأساسي 400×800 (استخدم `scale`) |
| `orb` | `size` `color` `phase` (مساعد بعينين تومضان) |
| `image` | `src` `frame`(`none`\|`phone`\|`browser`) `w` `h` `radius` `fit` `zoom{from,to,fx,fy}` `zoomUntil` `children[]` |
| `highlight` | `x y w h label color radius size` (داخل `image.children`) |
| `code` | `lines[]` `filename` `w` `h` `size` `cps` (تلوين تلقائي) |
| `terminal` | `lines[]` (نص أو `{t,color}`) `w` `h` `size` `cps` `gap` |
| `gauge` | `value` `color` `size` `fillDur` `live` `prefix` `suffix` |
| `bars` | `items[{label,value,color}]` `w` `gap` `size` |
| `counter` | `from` `to` `decimals` `prefix` `suffix` `size` `color` `countDur` |
| `ring` | `size` `color` `value` `fillDur` (ينتهي بعلامة ✓) |
| `line` | `from[x,y]` `to[x,y]` `color` `width` `dashed` |
| `stamp` | `kind`(`x`\|`check`) `size` `color` `width` |
| `arrow` | `dir`(`down\|up\|left\|right`) `color` |
| `burst` | `count` `color` `r0` `r1` `size` |
| `logo` | `src` أو `text` · `size` `fontSize` `color` |
| `bubble` | `w h color side text size lines[] dotsUntil` |
| `input` | `w h text cps size typeAt sendAt` |
| `grid` | `cols rows size gapX gapY colors[] mergeAt taps[{i,at}]` |
| `list` | `items[نص\|{text,icon,color,at}]` `mode`(`steps\|pipeline\|chips`) `w rowH gap size stagger` |

## القوالب (`kind`)

| القالب | خصائص المشهد |
|---|---|
| `big-text` | `icon` `text` `color` `size` `iconSize` |
| `steps` / `pipeline` / `chips` | `items` `stagger` `y` `at` |
| `compare` | `bad{text,icon,at}` `good{text,icon,at}` `strikeAt` |
| `roadmap` | `items[{text,icon,color,at}]` (2–4) |
| `orbit` | `items[أسماء أيقونات]` `radius` `speed` `center` |
| `showcase` | `src` `frame` `w` `h` `scale` `zoom` `highlights[]` `at` |
| `cta` | `icon` `iconSize` `typed` `inputAt` `typeAt` `sendAt` `moveAt` `result` |
| `outro` | `logo{src\|text,size}` `title` `subtitle` |

## الأيقونات

`bulb gear search folder file code terminal check x mic person android chip play chat image spark layout send heart phone rocket bolt chart globe lock star clock cloud download camera wifi cart gift book shield money mail` — القائمة الحيّة في `engine/registry.json`.

## الأوامر

`init` · `analyze` · `plan --audio` (مسودة آلية) · `brief` · `validate` · `preview [--strict]` · `render [--scale --workers --limit --out --keep-frames]` · `verify` · `all` · `registry [--check]`.


## توقيت الكلمات الدقيق (اختياري)

يقرأ المحرك ملف word_timing.json بجانب storyboard.json عند توفره. يسمح هذا الملف بإدخال حدود الكلمات من مراجعة بشرية أو من محاذاة صوتية خارجية، ويكون هو المصدر المعتمد بدلاً من توزيع زمن السطر حسب عدد الأحرف.

الشكل المطلوب:

```json
{
  "method": "manual-reviewed",
  "confidence": "high",
  "lines": [
    [[0.40, 0.72], [0.74, 1.08], [1.10, 1.62]],
    [[2.10, 2.48], [2.50, 3.20]]
  ]
}
```

كل صف يقابل سطرًا من script.txt، وكل زوج [start,end] يقابل كلمة بالترتيب. يجب أن تقع الأوقات داخل حدود السطر وبترتيب غير متداخل. إذا لم يوجد الملف، يبقى توقيت الكلمات تقديريًا ويُعلن ذلك في بيانات التشغيل؛ لا يدّعي المحرك محاذاة آلية دقيقة.

## الرسوم المتخصصة

الأمر python -m engine.cli visuals projects/NAME يولّد رسومات SVG محلية متخصصة للمشاهد big-text حسب مفردات النص (مثل الأقمار الصناعية، الخوادم، الهواتف، الشيفرة، الأمن والبيانات). هذه رسومات vector مولّدة بقواعد دلالية محلية وليست صورًا فوتوغرافية أو مخرجات نموذج توليد صور. يمكن تعديلها أو استبدالها يدويًا.

## مخرجات ضمان الجودة

بعد verify ينشئ المحرك:
- build/quality-report.json: نتائج الفحوصات وسبب نجاح/فشل كل فحص.
- build/metadata.json: معلومات الملف النهائي والدقة والصوت والحجم.
- build/thumbnail.jpg: صورة مصغرة مأخوذة من الفيديو نفسه.

تتضمن الفحوصات قياس ذروة الصوت، اكتشاف اللقطات السوداء، التأكد من تغير الصورة عبر عينات الفيديو، وفحص الترميز والدقة ومعدل الإطارات ومطابقة مدة الصوت.


## المحاذاة الآلية للكلمات

عند ضبط meta.word_alignment على كائن بمحرك faster-whisper، يستخدم GitHub Actions نموذج Whisper صغيرًا مجانيًا يعمل محليًا على CPU، ويكتب word_timing.json بتوقيتات الكلمات المستخرجة من الصوت. لا يحتاج إلى مفتاح API. مثال:

```json
"word_alignment": {"engine": "faster-whisper", "model": "tiny", "language": "ar"}
```

يُقارن النص المتعرف عليه بالنص الأصلي؛ الكلمات المتطابقة تستخدم طوابع Whisper الزمنية، وغير المتطابقة تُستكمل بتوزيع زمني داخل حدود السطر. تُحفظ نسبة التطابق ومستوى الثقة في الملف، لذلك لا تُعرض المحاذاة على أنها دقيقة إذا كان التعرف ضعيفًا. يمكن استخدام model بحجم tiny لتقليل التنزيل والوقت.


## سرعة التعليق وحزمة النشر

يمكن ضبط `meta.audio_speed` بين 0.85 و1.25. يستخدم المحرك مرشح FFmpeg `atempo` للحفاظ على طبقة الصوت قدر الإمكان، ثم يعيد إنشاء توقيت الكلمات على الصوت المعدّل. كما يمكن إضافة `meta.description` و`meta.tags` لتوليد `publish.json` مع بيانات جاهزة لوصف المنشور ووسومه.


## التصميم الصوتي الأصلي

عند تفعيل `meta.audio_design: true` يولّد المحرك موسيقى تقنية محيطية أصلية ومؤثرات انتقال/ختام محلية عبر FFmpeg، ثم يربطها ببدايات المشاهد ويستخدم خفض الموسيقى تلقائيًا أثناء التعليق الصوتي (sidechain ducking). لا يعتمد هذا المسار على مكتبات موسيقى مدفوعة أو مفاتيح API.
