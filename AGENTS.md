# تعليمات للوكلاء (Claude Code / Codex / أي وكيل)

عند طلب إنتاج فيديو: اقرأ **`DIRECTOR.md`** كاملًا ثم اتبع بروتوكوله (analyze ← storyboard ← validate ← preview ← فحص الصور ← render ← verify). مرجع الصيغة: `docs/STORYBOARD.md`. لا تعدّل `runtime/` إلا لإضافة عنصر/قالب جديد (وبعدها: `python -m engine.cli registry` ثم `python -m unittest tests.test_engine`). لا تُعلن النجاح قبل تشغيل الأوامر فعليًا وإرفاق مخرجاتها.
