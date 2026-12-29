"""Runs the site gate (check.py) under unittest/pytest."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SiteGate(unittest.TestCase):
    def test_check_passes(self):
        proc = subprocess.run([sys.executable, "check.py"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


    def test_external_citations_are_separate(self):
        data = json.loads((ROOT / "data/results.json").read_text())
        featured = [r["slug"] for r in data["results"] if r.get("publication", {}).get("featured")]
        self.assertEqual(featured, [
            "ququart-singleton-spectrum", "additive-mds-lifts", "elliptic-quantum-lrc",
            "hqsw-halfplane-profile-enclosure",
        ])
        public = json.loads((ROOT / "results.json").read_text())
        papers = data["site"]["ml_preprints"]
        self.assertEqual(public["ml_preprints"], papers)
        self.assertIn("https://arxiv.org/abs/2604.14174", [p["url"] for p in papers])
        for paper in papers:
            self.assertNotIn(paper["title"], [r["title"] for r in public["results"]])
            for path in ("index.html", "publications/index.html"):
                page = (ROOT / path).read_text()
                before, heading, after = page.partition("<h2>Machine learning preprints</h2>")
                self.assertTrue(heading)
                self.assertNotIn(paper["url"], before)
                self.assertEqual(after.count(f'href="{paper["url"]}"'), 1)
                for link in paper["links"].values():
                    self.assertIn(f'href="{link}"', after)
            self.assertIn(paper["url"], (ROOT / "llms.txt").read_text())

if __name__ == "__main__":
    unittest.main()
