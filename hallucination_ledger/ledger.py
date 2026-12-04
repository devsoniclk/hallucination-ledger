"""Append-only ledger of verified hallucinations, stored as JSON Lines.

Each record says which model (and version) produced which false claim, in
response to what, why it is false (with evidence URLs) and who verified it.
Records are hash-chained, so anyone can check that a published ledger has not
been edited after the fact. Records never contain personal data by policy."""
from __future__ import annotations
import hashlib, json, os, re
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional

KINDS = ["fabricated-fact", "fabricated-citation", "fabricated-quote", "wrong-number", "wrong-date",
         "nonexistent-entity", "misattribution", "outdated-fact", "code-api-hallucination", "other"]
SEVERITY = ["low", "medium", "high"]
REQUIRED = ["model", "prompt", "claim", "correction", "kind", "evidence", "verified_by", "observed"]
PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d\s().-]{8,}\d")


def canon(r: Dict) -> str:
    return json.dumps({k: v for k, v in r.items() if k not in ("hash",)}, sort_keys=True, separators=(",", ":"))


def validate(r: Dict) -> List[str]:
    e = [f"missing {k}" for k in REQUIRED if not r.get(k)]
    if r.get("kind") and r["kind"] not in KINDS:
        e.append(f"kind must be one of {KINDS}")
    if r.get("severity", "medium") not in SEVERITY:
        e.append(f"severity must be one of {SEVERITY}")
    ev = r.get("evidence") or []
    if not isinstance(ev, list) or not all(isinstance(u, str) and u.startswith(("https://", "http://", "doi:")) for u in ev):
        e.append("evidence must be a list of URLs or doi: references")
    for k in ("prompt", "claim", "correction", "notes"):
        if isinstance(r.get(k), str) and PII.search(r[k]):
            e.append(f"{k} looks like it contains an email or phone number; remove personal data")
    return e


class Ledger:
    def __init__(self, path: str):
        self.path = path

    def records(self) -> List[Dict]:
        if not os.path.exists(self.path):
            return []
        return [json.loads(l) for l in open(self.path) if l.strip()]

    def add(self, r: Dict, when: str = "") -> Dict:
        errs = validate(r)
        if errs:
            raise ValueError("; ".join(errs))
        recs = self.records()
        r = dict(r)
        r["id"] = f"HL-{len(recs) + 1:05d}"
        r["recorded"] = when or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        r["prev"] = recs[-1]["hash"] if recs else "0" * 64
        r["hash"] = hashlib.sha256(canon(r).encode()).hexdigest()
        with open(self.path, "a") as fh:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
        return r

    def verify(self) -> List[str]:
        errs, prev = [], "0" * 64
        for i, r in enumerate(self.records()):
            if r.get("prev") != prev:
                errs.append(f"record {i + 1} ({r.get('id')}): chain broken")
            if hashlib.sha256(canon(r).encode()).hexdigest() != r.get("hash"):
                errs.append(f"record {i + 1} ({r.get('id')}): content changed after recording")
            prev = r.get("hash")
        return errs

    def search(self, model: Optional[str] = None, topic: Optional[str] = None, kind: Optional[str] = None,
               text: Optional[str] = None) -> List[Dict]:
        out = []
        for r in self.records():
            if model and model.lower() not in r["model"].lower():
                continue
            if topic and topic.lower() not in [t.lower() for t in r.get("topics", [])]:
                continue
            if kind and r["kind"] != kind:
                continue
            if text and text.lower() not in (r["prompt"] + " " + r["claim"] + " " + r["correction"]).lower():
                continue
            out.append(r)
        return out

    def stats(self) -> Dict:
        by_model, by_kind, by_topic = {}, {}, {}
        for r in self.records():
            by_model[r["model"]] = by_model.get(r["model"], 0) + 1
            by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
            for t in r.get("topics", []):
                by_topic[t] = by_topic.get(t, 0) + 1
        return {"records": sum(by_model.values()), "by_model": by_model, "by_kind": by_kind, "by_topic": by_topic}
