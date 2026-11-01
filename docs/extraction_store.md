# Versioned extraction storage — Task 5.9

New runs use `scripts/run_quote_extraction.py`, the strict quote schema 2.0,
and deterministic anchoring. For example:

```bash
uv run python scripts/run_quote_extraction.py --corpus-root /path/to/mythosgraph --model gpt-6-luna --passage-id hesiod_theogony_perseus_xml:950 --dry-run
```

Remove `--dry-run` to call the model. Matching successful inputs reuse cached
runs; `--force` retains a new attempt alongside previous records.

`IntermediateStore` writes ignored local files under
`data/processed/extraction_v2`. Each request key includes the requested model,
prompt version/hash, both schema hashes, entity registry hash, source manifest
and passage-file hashes, source file hash, passage schema and exact text hash.
The response retains the returned model version, response ID/status, usage,
raw text, parsed proposals, anchoring issues and original proposal indices.
Mechanical validation is stored separately in the same unreviewed run record.

Run files are immutable and content-addressed, written atomically. Reloading
checks the content digest and request key. Failed responses remain available
but are not reused as successful cache entries. No extraction run constitutes
human approval.

Human decisions and account links are separate immutable events. Review
events contain an assertion snapshot and decision, allowing independent replay.
`save_review`, `save_link`, and `load_ledger` preserve review history and
conflicting accounts, replaying events chronologically through the Task 5.8
invariants. The application is responsible for authenticating human reviewers.
Historical Task 5.5 files remain in their original format.
