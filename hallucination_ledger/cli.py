from __future__ import annotations
import argparse, json, sys
from . import __version__
from .ledger import KINDS, Ledger


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hal-ledger", description="A searchable, tamper-evident ledger of verified AI hallucinations.")
    ap.add_argument("--ledger", default="ledger.jsonl")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a_ = sub.add_parser("add", help="add a record from a JSON file (or - for stdin)"); a_.add_argument("file")
    s = sub.add_parser("search", help="search records")
    s.add_argument("--model"); s.add_argument("--topic"); s.add_argument("--kind", choices=KINDS); s.add_argument("--text")
    s.add_argument("--format", choices=["text", "json"], default="text")
    sub.add_parser("stats", help="counts by model, kind and topic")
    sub.add_parser("verify", help="check the hash chain")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    L = Ledger(a.ledger)
    if a.cmd == "add":
        rec = json.load(sys.stdin if a.file == "-" else open(a.file))
        try:
            r = L.add(rec)
        except ValueError as e:
            print(f"rejected: {e}"); return 1
        print(f"added {r['id']} ({r['hash'][:12]})"); return 0
    if a.cmd == "verify":
        errs = L.verify()
        for e in errs:
            print(f"FAIL: {e}")
        print(f"{len(L.records())} records, chain intact" if not errs else f"{len(errs)} problem(s)")
        return 1 if errs else 0
    if a.cmd == "stats":
        print(json.dumps(L.stats(), indent=2)); return 0
    hits = L.search(a.model, a.topic, a.kind, a.text)
    if a.format == "json":
        print(json.dumps(hits, indent=2)); return 0
    for r in hits:
        print(f"{r['id']}  {r['model']}  [{r['kind']}]  {', '.join(r.get('topics', []))}")
        print(f"  claimed:  {r['claim']}")
        print(f"  actually: {r['correction']}")
        print(f"  evidence: {r['evidence'][0]}")
    print(f"{len(hits)} record(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
