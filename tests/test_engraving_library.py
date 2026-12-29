"""CLI regression and curated source-location checks, not musical accuracy tests."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/piano-engraving/scripts/engraving_library.py"
LIBRARY = ROOT / "docs/engraving"
spec = importlib.util.spec_from_file_location("engraving_skill_locator", SCRIPT)
locator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locator)


class EngravingLibraryTests(unittest.TestCase):
    def run_cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, "-X", "utf8", "-B", str(SCRIPT),
                                 "--repo", str(ROOT), *args], capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr.decode("utf8"))
        return json.loads(result.stdout) if expected == 0 else result

    def test_existing_topic_listing_and_all_twenty_routes(self):
        listed = self.run_cli("--list-topics")["topics"]
        self.assertEqual(len(listed), 20)
        for topic, names in listed.items():
            with self.subTest(topic=topic):
                data = self.run_cli("--topic", topic)
                self.assertNotIn("matches", data)
                self.assertEqual(data["references"], [str(LIBRARY / n) for n in names])
                self.assertTrue(all(Path(p).is_file() for p in data["references"]))

    def test_curated_source_locations(self):
        cases = [
            ("notation", "6:3 等值", "DOUBLED_TUPLET_STUDY.md"),
            ("rhythm", "摇摆 共同起点", "SWING_ALIGNMENT_STUDY.md"),
            ("piano", "S.P. A八度", "PREFERENCES.md"),
            ("baseline", "共同Segment 保存", "USER_COMBINED_REVIEW.md"),
            ("cross-staff", "跨谱表 休止", "CROSS_STAFF_STUDY.md"),
        ]
        for topic, question, expected in cases:
            with self.subTest(question=question):
                data = self.run_cli("--topic", topic, "--query", question, "--limit", "3")
                self.assertIn(expected, [Path(m["path"]).name for m in data["matches"]])
                self.assertLessEqual(len(data["matches"]), 3)
                self.assertEqual(data["references"], [m["path"] for m in data["matches"]])
                self.assertEqual(len(set(data["references"])), len(data["references"]))
                for match in data["matches"]:
                    self.assertGreater(match["line"], 0)
                    self.assertLessEqual(len(match["excerpt"]), 700)
                    source = Path(match["path"]).read_text(encoding="utf8")
                    self.assertIn(match["excerpt"].strip("…"), source)
                    lines = source.splitlines()
                    self.assertTrue(lines[match["line"] - 1].strip())

    def test_fullwidth_ratio_works_like_ascii(self):
        def matches(query):
            return self.run_cli("--topic", "notation", "--query", query)["matches"]
        self.assertEqual(matches("６：３ 等值"), matches("6:3 等值"))

    def test_missing_query_has_no_fake_references(self):
        data = self.run_cli("--topic", "notation", "--query", "zzzz_unmatched_268034")
        self.assertEqual(data["matches"], [])
        self.assertEqual(data["references"], [])
        self.assertEqual(data["matching_files"], 0)
        self.assertEqual(len(data["start_here"]), 3)

    def test_all_scores_have_a_readable_entry_in_cases(self):
        records = json.loads((LIBRARY / "progress.json").read_text(encoding="utf8"))["corpus"]
        index = (LIBRARY / "corpus/INDEX.md").read_text(encoding="utf8")
        self.assertEqual(len(records["closeout_records"]), records["planned_scores"])
        for score, record in records["closeout_records"].items():
            name = record["note"]
            self.assertIn(name, locator.TOPICS["cases"])
            self.assertIn(f"(../{name}#{score.lower()})", index)
            article = (LIBRARY / name).read_text(encoding="utf8").partition(locator.NOTES_MARKER)[0]
            self.assertIn(f'## {score}　', article)
            self.assertIn(f'<a id="{score.lower()}"></a>', article)

    def test_current_case_by_title_number_and_measure(self):
        for topic, question, expected in [
            ("cases", "Kura Kura", "A080"),
            ("cases", "A081", "A081"),
            ("curves", "跨谱表 弧 绕回 末音", "跨谱表的弧"),
            ("piano", "第97小节 渐强", "第 97 小节"),
        ]:
            with self.subTest(question=question):
                data = self.run_cli("--topic", topic, "--query", question)
                self.assertIn(expected, data["matches"][0]["heading"])
                for row in data["matches"]:
                    document = Path(row["path"]).read_text(encoding="utf8")
                    self.assertIn(row["excerpt"].strip("…"), document.partition(locator.NOTES_MARKER)[0])

    def test_catalog_matches_all_scores_and_has_no_private_links(self):
        script = runpy.run_path(str(ROOT / "tools/engraving/build_catalog.py"))
        index, cards = script["catalog"](LIBRARY / "corpus", private=False)
        self.assertEqual(index, (LIBRARY / "corpus/INDEX.md").read_text(encoding="utf8"))
        html = script["viewer"](cards)
        data = re.search(r'<script type="application/json" id="scores">(.*?)</script>', html, re.S)
        self.assertEqual(json.loads(data[1]), cards)
        self.assertNotIn("file://", html)
        self.assertNotIn("source_path", html)
        self.assertEqual(len(cards), 146)
        self.assertEqual(sum(c["pages"] for c in cards), 1135)
        self.assertEqual(len(set(c["id"] for c in cards)), len(cards))
        self.assertEqual(len(set(c["comparison"] for c in cards)), 26)
        for card in cards:
            self.assertTrue(card["comparison"])
            self.assertNotIn("](#", card["comparison"])
            self.assertIn(f'第 {card["page"]} 页', card["advice"], card["id"])
            self.assertFalse(card["filename"])
            self.assertFalse({"images", "boards", "pdf", "first", "note"}.intersection(card))
            self.assertLessEqual(card["page"], card["pages"])
        self.assertNotIn('</script><script>', script["viewer"]([{"title": "</script><script>"}]))

    def test_old_measurements_are_available_on_request(self):
        name = "AVID_WIDTH_BUDGET.md"
        # A historical number in the raw study, absent from the current advice.
        query = "184.39102mm"
        old = self.run_cli("--topic", "layout", "--query", query, "--notes")
        self.assertIn(name, [Path(p).name for p in old["references"]])
        current = self.run_cli("--topic", "layout", "--query", query)
        self.assertNotIn(name, [Path(p).name for p in current["references"]])
        self.run_cli("--topic", "layout", "--notes", expected=2)

    def test_invalid_limits_and_empty_search(self):
        for args in [("--limit", "3"), ("--query", "rest", "--limit", "0"),
                     ("--query", "rest", "--limit", "21"), ("--query", "   ")]:
            with self.subTest(args=args):
                self.run_cli(*args, expected=2)

    def test_search_keeps_library_sources_unchanged(self):
        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in LIBRARY.rglob("*.md")}
        before = snapshot()
        self.run_cli("--topic", "spacing", "--query", "变音记号 共同时间列", "--limit", "2")
        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main()
