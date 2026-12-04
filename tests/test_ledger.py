import io, json, os, tempfile, unittest
from contextlib import redirect_stdout
from hallucination_ledger.cli import main
from hallucination_ledger.ledger import Ledger, validate

EX = os.path.join(os.path.dirname(__file__), "..", "examples", "record.example.json")
REC = json.load(open(EX))


class T(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(validate(REC), [])
        self.assertTrue(validate({**REC, "evidence": ["not a url"]}))
        self.assertTrue(any("personal data" in e for e in validate({**REC, "prompt": "mail me at a.b@example.com"})))

    def test_chain_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl"); L = Ledger(p)
            L.add(REC, when="t1"); L.add({**REC, "model": "other/model", "kind": "wrong-date", "topics": ["history"]}, when="t2")
            self.assertEqual(L.verify(), [])
            lines = open(p).read().splitlines()
            r = json.loads(lines[0]); r["claim"] = "edited"; lines[0] = json.dumps(r)
            open(p, "w").write("\n".join(lines) + "\n")
            self.assertTrue(any("changed" in e for e in L.verify()))

    def test_search_stats(self):
        with tempfile.TemporaryDirectory() as d:
            L = Ledger(os.path.join(d, "l.jsonl"))
            L.add(REC); L.add({**REC, "model": "other/model", "kind": "wrong-date", "topics": ["history"]})
            self.assertEqual(len(L.search(model="example-lab")), 1)
            self.assertEqual(len(L.search(topic="citations")), 1)
            self.assertEqual(len(L.search(text="vaswani")), 2)
            self.assertEqual(L.stats()["by_kind"], {"misattribution": 1, "wrong-date": 1})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--ledger", p, "add", EX]), 0)
                self.assertEqual(main(["--ledger", p, "verify"]), 0)
                self.assertEqual(main(["--ledger", p, "search", "--kind", "misattribution"]), 0)


if __name__ == "__main__":
    unittest.main()
