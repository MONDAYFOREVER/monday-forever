"""Synthetic integration checks for microMonday. No real model required."""
import tempfile
from pathlib import Path
import unittest
from microMonday import Memory, LocalBackend, control, Session

class PrototypeTests(unittest.TestCase):
    def test_memory_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"memory.sqlite"
            m=Memory(p)
            i=m.add("Synthetic test note")
            m.close()
            m=Memory(p)
            self.assertEqual(m.search("synthetic")[0][0],i)
            self.assertEqual(m.forget(i),1)
            self.assertFalse(m.search("synthetic"))
            m.close()

    def test_sensitive_context(self):
        for lang in ("fr","en"):
            prompt,weights,sarcasm=control(lang,serious=1,vulnerability=1)
            self.assertEqual(sarcasm,0)
            self.assertAlmostEqual(sum(weights.values()),1)
            self.assertIn("Avoid jokes",prompt)

    def test_reject_remote_backend(self):
        for url in ("http://example.com","http://192.0.2.1","https://127.0.0.1",
                    "http://127.0.0.1@example.com","http://user:pass@127.0.0.1"):
            with self.subTest(url=url),self.assertRaises(ValueError):
                LocalBackend(url,"test")
        self.assertEqual(LocalBackend("http://127.0.0.1:8080","test").url,
                         "http://127.0.0.1:8080/v1/chat/completions")

    def test_invalid_context(self):
        for value in (-.1,1.1,float("nan")):
            with self.assertRaises(ValueError):
                control("fr",serious=value)

    def test_bilingual(self):
        self.assertIn("French",control("fr")[0])
        self.assertIn("English",control("en")[0])

    def test_ephemeral_session(self):
        class Backend:
            def generate(self,messages):
                self.last=list(messages)
                return "synthetic reply"
        b=Backend()
        s=Session(b,"system",max_turns=1)
        s.reply("first")
        s.reply("second")
        self.assertEqual(len(b.last),4)
        self.assertEqual(len(s.history),2)
        s.reply("third")
        self.assertNotIn("first",[m["content"] for m in b.last])
        s.reset()
        self.assertEqual(s.history,[])
    def test_failed_turn_not_saved(self):
        class Backend:
            def generate(self,messages):
                raise OSError("test failure")
        s=Session(Backend(),"system")
        with self.assertRaises(OSError):
            s.reply("test")
        self.assertFalse(s.history)
    def test_explicit_memory_selection(self):
        with tempfile.TemporaryDirectory() as d:
            m=Memory(Path(d)/"memory.sqlite")
            a=m.add("alpha")
            b=m.add("beta")
            self.assertEqual([x[0] for x in m.select([b,a,b])],[b,a])
            with self.assertRaises(ValueError):
                m.select([999])
            m.close()

if __name__=="__main__":
    unittest.main()
