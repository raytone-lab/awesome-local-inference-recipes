import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from hf_extract import extract, range_endpoint_only, stated_as_point, parse_cell
import check_ranges

def row(rid, tok, metric, note=""): return {"id": rid, "tok_s": tok, "metric": metric, "source_note": note}

class RangeEndpoint(unittest.TestCase):
    def test_endpoint_only(self):
        self.assertTrue(range_endpoint_only("| 14.9–17.7 tok/s |", 14.9))
        self.assertTrue(range_endpoint_only("40.0-49.8 tok/s sustained", 40))
        self.assertFalse(range_endpoint_only("lifetime 42.39 tok/s (40.0–49.8 sustained)", 42.39))
        self.assertFalse(range_endpoint_only("decode 12 tok/s", 12))
        self.assertFalse(range_endpoint_only("2026-10-14: 10 tok/s", 10))
        for t in ("50 to 60 tok/s", "50 — 60 tok/s", "50 tok/s to 60 tok/s", "decode 40–49.", "40–49 tok/s on a 40 gb GPU",
                  "50 TOK/S to 60 TOK/S", "50 tokens per second to 60 tokens per second"):
            for v in ((40, 49) if "40" in t else (50, 60)): self.assertTrue(range_endpoint_only(t, v), (t, v))
        self.assertTrue(stated_as_point("a 16B model at 16 tok/s", 16))
        self.assertFalse(stated_as_point("150 tok/s", 50))
        self.assertTrue(stated_as_point("median 79.5 tok/s (69.9–84.3)", 79.5))

class Extract(unittest.TestCase):
    CARD = "Measured on RTX 4090.\n\n| Setup | Decode |\n|---|---|\n| Q4_K_M | {} |\n"
    def test_point_is_primary(self):
        e = extract("a/b", self.CARD.format("50.2 tok/s"))
        self.assertEqual(e["primary"]["gen"], 50.2); self.assertEqual(e["range_review"], [])
    def test_range_goes_to_review(self):
        e = extract("a/b", self.CARD.format("50.2–58.0 tok/s"))
        self.assertIsNone(e["primary"]); self.assertEqual((e["range_review"][0]["gen"], e["range_review"][0]["gen_hi"]), (50.2, 58.0))
    def test_range_words_parse_as_range(self):
        for t in ("50 to 60 tok/s", "50 — 60 tok/s", "50～60 tok/s", "50 tok/s to 60 tok/s", "50 to 60", "50 TO 60", "50 tok/s to 60"):
            self.assertEqual((parse_cell(t)["v"], parse_cell(t)["hi"]), (50, 60), t)
        self.assertIsNone(extract("a/b", self.CARD.format("50 to 60 tok/s"))["primary"])
    def test_range_key_differs_from_point(self):
        seen = set()
        extract("a/b", self.CARD.format("50.2 tok/s"), seen_rows=seen)
        e = extract("a/c", self.CARD.format("50.2–58.0 tok/s"), seen_rows=seen)
        self.assertFalse(e["rows"][0]["duplicate"])
        self.assertNotEqual(e["table_fingerprint"], extract("a/b", self.CARD.format("50.2 tok/s"))["table_fingerprint"])

class CheckRanges(unittest.TestCase):
    def test_signals(self):
        got = {rid for rid, _, _ in check_ranges.suspects([
            row("a", 40, "40–49 tok/s"), row("b", 139, "short 139–144，取下限 139"), row("c", 59, "59–62，取低值 59 作主值"),
            row("d", 14.9, "14.9 tok/s 生成", "原文: | 14.9–17.7 tok/s |"),
            row("e", 50, "50 tok/s; 60–70 on code"), row("f", 10, "2026-10-14–2026-10-20 测 10 tok/s"),
            row("x-121", 55, "55–57"), row("g", None, "1–2"), row("h", 49, "40–49 tok/s"), row("i", 1200, "1200-1400 tok/s"),
            row("j", 140, "读入冷/热 113/140"), row("k", 27, "页面模型名 qwen3.8-27b-8bit，解码 27"),
            row("l", 30, "首发 – 11-29 UTC+8，11-30 补抓；解码 30"), row("m", 60, "50 Tokens per second to 60 tokens per second")])}
        self.assertEqual(got, {"a", "b", "c", "d", "h", "i", "m"})
    def test_runs_on_data(self):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()) as out: check_ranges.main()
        self.assertIn("warning only", out.getvalue())

if __name__ == "__main__": unittest.main()
