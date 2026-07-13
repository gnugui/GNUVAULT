# SPDX-License-Identifier: GPL-3.0-or-later
# GNUVAULT — Shamir + ceremony tests. Run: python3 test_shamir.py
import itertools, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shamir
from ceremony import genesis, reconstruct, ShamirOverseer
from gnuvault import GnuVault

def test_any_k_of_n():
    s = os.urandom(32); sh = shamir.split(s, 5, 3)
    assert all(shamir.combine(list(c)) == s for c in itertools.combinations(sh, 3))
    assert shamir.combine(sh[:2]) != s

def test_aes_field_vector():
    assert shamir._mul(0x53, 0xCA) == 0x01     # known AES GF(2^8) multiply vector

def test_genesis_manifest_no_secret():
    import json
    sh, m = genesis(3, 5)
    assert all(x not in json.dumps(m.to_dict()) for x in sh)

def test_quorum_overseer_roundtrip():
    sh, m = genesis(3, 5); v = GnuVault()
    b = v.seal_with(ShamirOverseer([sh[0], sh[1], sh[2]], m), "secret")
    assert v.open_with(ShamirOverseer([sh[2], sh[3], sh[4]], m), b) in (b"secret", "secret")
    try:
        reconstruct(sh[:2], m); assert False
    except ValueError:
        pass

if __name__ == "__main__":
    fns = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    ok = sum(1 for n, f in fns if (f() or True) and print(f"  ✓ {n}") is None)
    print(f"\n{ok}/{len(fns)} passed")
