# Standalone source payload

This directory contains the base64-encoded segments of the standalone CreditTrace v0.3.1 source archive. The segments are stored as ordinary text files so the complete runnable package can be versioned and verified in this branch.

From `credittrace-kita-work-sample/`, reconstruct and verify the archive:

```bash
python scripts/reassemble_source_release.py
```

The reassembly script checks that all 16 ordered parts are present and verifies SHA-256:
`152bed654a0cfc5f140db98bb30924dcc32f49c717bff2163038f15c3b19a8a4`.

The archive includes the Python package, test suite, deterministic synthetic-data generators, analysis scripts, project documentation and minimal seed fixtures. Generated corpus data and demo PDFs are recreated by the included scripts.
