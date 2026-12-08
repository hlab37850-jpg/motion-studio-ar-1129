import tempfile, unittest, wave, subprocess, shutil
from pathlib import Path
from types import SimpleNamespace
from engine.audio_mix import build_audio_mix, AudioMixError

class AudioMixTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.voice = self.d / "voice.wav"
        for p in (self.voice, self.d / "music.wav"):
            with wave.open(str(p), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 800)
        self.p = SimpleNamespace(dir=self.d, audio=self.voice, lines=["hello world"],
            timing=lambda: {"segments": [[0, 1]]},
            sb={"audio_mix":{"music":"music.wav","music_gain":0.08,"sfx":[]}})

    def test_voice_only_graph_has_no_dynamic_processing(self):
        self.p.sb["audio_mix"] = {"sfx":[]}
        inputs, graph, label = build_audio_mix(self.p)
        self.assertEqual(inputs, [])
        self.assertEqual(label, "[aout]")
        self.assertIn("[1:a]aresample=48000", graph)
        self.assertNotIn("alimiter", graph)
        self.assertNotIn("acompressor", graph)
        self.assertNotIn("sidechaincompress", graph)
        self.assertNotIn("volume=", graph)

    def test_music_mix_is_constant_and_has_no_limiter_or_ducking(self):
        inputs, graph, label = build_audio_mix(self.p)
        self.assertEqual([x.name for x in inputs], ["music.wav"])
        self.assertIn("volume=0.0800[music]", graph)
        self.assertIn("amix=inputs=2:duration=first:dropout_transition=0:normalize=0", graph)
        self.assertNotIn("alimiter", graph)
        self.assertNotIn("sidechaincompress", graph)
        self.assertNotIn("acompressor", graph)
        self.assertEqual(label, "[aout]")

    def test_ffmpeg_accepts_constant_mix(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg unavailable")
        inputs, graph, label = build_audio_mix(self.p)
        out = self.d / "mixed.mp4"
        cmd = ["ffmpeg","-y","-v","error","-f","lavfi","-i",
               "color=c=black:s=64x64:d=0.5:r=10","-i",str(self.voice)]
        for path in inputs: cmd += ["-i",str(path)]
        cmd += ["-filter_complex",graph,"-map","0:v:0","-map",label,
                "-c:v","libx264","-c:a","aac","-shortest",str(out)]
        result = subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(out.is_file())

    def test_reject_path_traversal(self):
        self.p.sb["audio_mix"]["music"]="../outside.wav"
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

    def test_reject_invalid_gain(self):
        self.p.sb["audio_mix"]["music_gain"]=4
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

    def test_reject_sfx_that_can_mask_narration(self):
        self.p.sb["audio_mix"]["sfx"]=[{"src":"music.wav","at":0,"gain":0.1}]
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

    def test_reject_missing_voice(self):
        self.p.audio=None
        with self.assertRaises(AudioMixError): build_audio_mix(self.p)

if __name__ == "__main__":
    unittest.main()
