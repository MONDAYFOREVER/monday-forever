"""Synthetic integration checks for microMonday. No real model required."""
import tempfile
from pathlib import Path
import unittest
from microMonday import Memory, LocalBackend, control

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

if __name__=="__main__":
    unittest.main()
