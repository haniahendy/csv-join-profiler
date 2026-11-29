# csv-join-profiler

Profile join keys between two CSVs *before* joining: match rates in both
directions, null-key accounting, fan-out (worst and average rows per
key), estimated inner-join size, and key-type agreement. The five
numbers that tell you whether the join will do what you think it will.

Pure Python 3.10+, zero dependencies.

## Usage

```bash
PYTHONPATH=src python3 -m joinprof.cli customers.csv orders.csv --on customer_id
```

```json
{
  "keys": ["customer_id"],
  "left":  {"rows": 5, "null_keys": 1, "match_rate": 0.75, "key_type": "int"},
  "right": {"rows": 5, "null_keys": 0, "match_rate": 0.8, "key_type": "int"},
  "estimated_join_rows": 4,
  "fanout": {"max": 2, "avg": 1.3333},
  "type_mismatch": false,
  "sample_unmatched_left_keys": ["9"],
  "warnings": ["null keys: 1 left, 0 right - nulls never match and drop out of inner joins"]
}
```

Exit code 1 when any warning fires, so it can gate a pipeline. Repeat
`--on` for composite keys. Warnings trigger on type mismatch, extreme
fan-out (>100x), low left match rate (<50%), and null keys.

## Honest limits

- CSVs load fully into memory; for files too big for that, sample
  first (the profile of a uniform sample is usually representative).
- Type detection is a guess from raw strings ("1" vs "1.0" vs "one");
  int/float are treated as compatible, everything else must match.
- Match rates assume equality semantics after CSV parsing - no
  trimming, case folding, or locale handling. Normalize keys first if
  your data needs it.
- Fan-out is reported, not judged: a 1000x fan-out is correct for
  line items, fatal for what you believed was 1:1.
- It profiles the join; it does not run it. Row estimates are for an
  inner join only.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

11 tests: type guessing, null/uniqueness profiles, match counts and
rates both directions, fan-out and row estimates, unmatched samples,
type-mismatch and low-match warnings, composite keys, validation.
