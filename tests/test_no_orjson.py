"""bond_async must not load orjson.

Every orjson release up to 3.13.0 has unpatched critical flaws, with no fixed
release: https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/
bond_async parses JSON from the Bond (HTTP responses and BPUP datagrams), so it
uses the standard library's json module instead.
"""

import subprocess
import sys


def test_importing_bond_async_does_not_load_orjson():
    code = (
        "import sys, bond_async, bond_async.bond, bond_async.bpup; "
        "sys.exit(1 if 'orjson' in sys.modules else 0)"
    )
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0
