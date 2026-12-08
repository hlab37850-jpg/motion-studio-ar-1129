import unittest
from engine.plan import visual_spec

class PlannerTests(unittest.TestCase):
    def test_steps_phrase_selects_pipeline(self):
        spec = visual_spec("الطلب الجيد يحتاج إلى ثلاث خطوات فقط", 2.5)
        self.assertEqual(spec["kind"], "pipeline")
        self.assertEqual(len(spec["items"]), 3)

    def test_final_call_to_action_selects_cta(self):
        spec = visual_spec("اكتب فكرتك في التعليقات", 3.0, final=True)
        self.assertEqual(spec["kind"], "cta")
        self.assertEqual(spec["icon"], "chat")

    def test_short_or_non_final_cta_uses_safe_default(self):
        spec = visual_spec("اكتب فكرتك في التعليقات", 1.0, final=True)
        self.assertEqual(spec["kind"], "big-text")

    def test_code_topic_keeps_relevant_icon(self):
        spec = visual_spec("اكتب الكود وشغّل التطبيق", 2.0)
        self.assertEqual(spec["icon"], "code")

if __name__ == "__main__":
    unittest.main()
