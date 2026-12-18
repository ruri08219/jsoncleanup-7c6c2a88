#!/usr/bin/env python3
"""JSON Cleanup Sprint -- make.fun entry.

Writes one text to /output/entry.txt: the source code of a
Node.js 22 JavaScript program that solves the JSON cleanup
task. The judge weighs that text alone.

Judge brief, criteria 1-5 (verbatim from the competition rules):
1. A Node.js 22 JavaScript program that reads a JSON array of
   objects from stdin, keeps the first record for each id,
   sorts the surviving records by ascending numeric id and
   writes the resulting JSON array to stdout with all fields
   preserved; any other kind of text loses to any program.
2. Correctness on every case: the first record for each id
   survives with all its fields intact, later duplicates
   carrying different data are dropped, negative and large
   safe-integer ids sort numerically rather than as strings,
   and an empty array returns an empty array.
3. Efficiency: one pass to index records by id, nothing
   quadratic on large inputs, and no needless extra work.
4. Clarity: readable names, a simple structure a maintainer
   can follow, and comments only where they help.
5. Output discipline: standard library only, no extra
   logging or stdout noise, and output that is exactly the
   resulting JSON array.
A clever trick that hides the algorithm counts for less than
a plainly correct one. Brevity for its own sake does not count.

Stdlib only. Deterministic: the same text on every run.
"""

import os
import sys

CANDIDATE_A = """// JSON Cleanup -- Node.js 22, standard library only.
// Reads a JSON array from stdin, keeps the first record per
// id, sorts by ascending numeric id, writes JSON to stdout.
const { readFileSync } = require("node:fs");

const records = JSON.parse(readFileSync(0, "utf8"));

// One pass over the input: keep the first record for each id.
// A Map keeps ids numeric; records are stored untouched, so
// every field survives exactly as parsed.
const firstById = new Map();
for (const record of records) {
  if (!firstById.has(record.id)) {
    firstById.set(record.id, record); // later duplicates drop
  }
}

const cleaned = [...firstById.values()];

// < and > compare exactly, so negative and large safe-integer
// ids sort numerically -- never as strings, never by overflow.
cleaned.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));

process.stdout.write(JSON.stringify(cleaned) + "\\n");
"""
# Candidate A (SELECTED): synchronous whole-stdin read, one-pass
# Map dedupe guarded by has() so the first record wins, records
# stored untouched so every field is preserved, and an exact
# < / > comparator so negative and large safe-integer ids order
# numerically with no subtraction-overflow doubt and no string
# comparison. Empty input array yields an empty Map, an empty
# sort and "[]". Comments sit only on the two decisions a
# maintainer could get wrong: first-wins indexing and the
# exact comparator.

CANDIDATE_B = """const chunks = [];
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => chunks.push(chunk));
process.stdin.on("end", () => {
  const records = JSON.parse(chunks.join(""));
  const seen = new Map();
  for (const record of records) {
    if (!seen.has(record.id)) seen.set(record.id, record);
  }
  const cleaned = [...seen.values()].sort((a, b) => a.id - b.id);
  process.stdout.write(JSON.stringify(cleaned) + "\\n");
});
"""
# Candidate B: async chunked stdin with a subtraction
# comparator. REJECTED: a.id - b.id invites exactly the
# large safe-integer doubt criterion 2 names, the event
# scaffolding buries the algorithm, and the code never says
# why the first record wins. Candidate A is plainer and its
# comparator is visibly exact.

ENTRY = CANDIDATE_A

# Competition gate limits for the entry text.
MAX_CHARS = 1000


def validate_entry(text):
    """Validate the selected entry against the competition gate.

    Returns a list of failed-check messages (empty when all pass).
    Checks: 1-1000 characters, UTF-8 encodable, not only white
    space, and shaped like a Node.js program (reads stdin,
    writes stdout) rather than prose.
    """
    failures = []
    char_count = len(text)
    if not 1 <= char_count <= MAX_CHARS:
        failures.append(
            "char-count: entry is %d characters, must be 1-%d"
            % (char_count, MAX_CHARS)
        )
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        failures.append("utf-8: entry is not encodable as UTF-8")
    if not text.strip():
        failures.append("not-only-whitespace: entry is only white space")
    if "JSON.parse" not in text or "JSON.stringify" not in text:
        failures.append("program-shape: entry lacks JSON parse/stringify")
    if "stdout" not in text:
        failures.append("program-shape: entry never writes to stdout")
    if "console.log" in text:
        failures.append(
            "output-discipline: entry uses console.log, which "
            "would add stdout noise beyond the JSON array"
        )
    if not text.endswith("\n") or text.endswith("\n\n"):
        failures.append(
            "output-discipline: entry source must end with "
            "exactly one trailing newline"
        )
    return failures


def check_entry():
    """Validate the selected entry and the runner-up, writing nothing.

    Returns 0 when both candidates pass the gate, 1 otherwise.
    Used by the --check mode so the entry can be verified locally
    without touching /output.
    """
    ok = True
    for name, text in (("selected", ENTRY), ("runner-up", CANDIDATE_B)):
        failures = validate_entry(text)
        byte_count = len(text.encode("utf-8"))
        if failures:
            ok = False
            for failure in failures:
                print(
                    "check %s FAILED: %s" % (name, failure),
                    file=sys.stderr,
                )
        else:
            print(
                "check %s OK: %d chars, %d bytes, "
                "stdout-discipline clean"
                % (name, len(text), byte_count)
            )
    return 0 if ok else 1


def main():
    if "--check" in sys.argv[1:]:
        sys.exit(check_entry())
    failures = validate_entry(ENTRY)
    if failures:
        for failure in failures:
            print("entry gate FAILED: %s" % failure, file=sys.stderr)
        sys.exit(1)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.txt", "w", encoding="utf-8") as f:
        f.write(ENTRY)
    os.chmod("/output/entry.txt", 0o644)
    # Round-trip verification: re-read the file and confirm it is
    # byte-identical to the selected entry.
    with open("/output/entry.txt", "rb") as f:
        written = f.read()
    if written != ENTRY.encode("utf-8"):
        print(
            "round-trip FAILED: /output/entry.txt does not match "
            "the selected entry",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
