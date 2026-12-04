# Evidence accompanying the 4 December 2026 review

The [current review](../../paper/Architecture_and_Evidence.md) distinguishes historical measurements, rerun tests,
artifact cross-checks and proposed mechanisms. The publication includes:

- [Phase 19 comparison](review/phase19_comparison.json): complete-run totals, rounds, solved identifiers, event hashes,
  fixed G85/G86 thresholds and the incomplete seed80 result.
- [G82 grown audit](review/p19v2_grown_g82_report.json) and [partial seed80 audit](review/p19v2_seed80_g82_report.json):
  exact denominators and verification counts; rejected proof text is omitted.
- [Cross-check summary](review/crosschecks.json): 11 complete streams, two partial streams and five G82 recounts.
- [Historical review test summary](review/test_summary.json), [environment](review/environment.json), and
  [source provenance](review/source_provenance.json).
- [Release validation](review/release_validation.json) records the separate publication checks.

The [figure design note](../figure_design.md) identifies the editable sources, design workflow and rebuild requirements.

Raw event streams, generated Lean caches, per-job operational logs, orchestration records and downloaded third-party
corpora remain outside this release. Therefore the stream audits cannot be independently reproduced from these
summaries alone. Hashes identify retained artifacts but do not establish their contents without the underlying files.
No assertion is made that aggregate evidence is a full replication package.

The review's 18/18 regression result is a historical rerun in an isolated copy of the audited workspace. It did not
retrain every proposer, repeat all benchmark runs or rerun the full cloud comparison. The publication checkout is
separately checked with the 6 safety and 12 architecture contract tests and `tools/check_publication.py`.

G85 and G86 remain FAIL. Seed80 remains INCONCLUSIVE. No publication edit changes a denominator, threshold or outcome.
The original paper and historical log retain their original scope through G72; this current review supersedes them
where later observations establish a more precise implementation boundary.

The publication checker scans the publishable working tree, PDF text and metadata for common credential, personal-path
and operational-ID patterns. It does not certify the absence of every possible secret, and it does not rewrite Git
history. Existing personal provenance and demo-ledger paths were replaced by non-identifying archive or repository-relative references in the current tree.
