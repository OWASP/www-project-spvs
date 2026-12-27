# Reporting Issues
Contact the project leaders listed on the project webpage to report security issues

Please report privately rather than opening a public issue, including for a
vulnerability in one of the reference tools under
[`toolkit/`](toolkit/).

### Leaders
* [Farshad Abasi](mailto:farshad.abasi@owasp.org)
* [Cameron W](mailto:cameron.w@owasp.org)
* [Evan Borysko](mailto:evan.borysko@owasp.org)

## How this repository scans itself

The code under `toolkit/`, this repository's own workflow definitions, and its
full commit history are scanned on a weekly schedule and on every relevant pull
request. [`SECURITY_SCANNING.md`](SECURITY_SCANNING.md) documents what runs,
which SPVS controls it satisfies, what it deliberately does **not** cover, and
how to triage a finding.

That document is also the answer to "does SPVS follow its own standard?" --
each scan is mapped to the control it implements.
