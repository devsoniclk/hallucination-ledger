# hallucination-ledger

**A searchable, tamper-evident record of verified AI hallucinations.**

Research benchmarks measure how often models hallucinate. Nobody keeps the actual cases: which model, which version, what it claimed, what is true, and the evidence. `hallucination-ledger` is a small record format and CLI for building that record, by a team, a newsroom, a law firm or a public project.

```bash
pip install git+https://github.com/devsoniclk/hallucination-ledger
hal-ledger add examples/record.example.json
hal-ledger search --model example-lab --kind misattribution
hal-ledger search --topic citations --text transformer
hal-ledger stats
hal-ledger verify                       # detects any record edited after the fact
```

Each record holds the model and version, prompt, false claim, correction, kind (fabricated citation, wrong number, nonexistent entity and others), severity, topics, evidence URLs, date observed and verifier. Records are hash-chained in JSON Lines, so a published ledger can be checked for later edits. Records that look like they contain emails or phone numbers are rejected: the ledger is about models, not people.

The example record is fictional and shows structure only. MIT licensed, no dependencies.

## Tests

```bash
python3 -m unittest discover -s tests
```
