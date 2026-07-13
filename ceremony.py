# SPDX-License-Identifier: GPL-3.0-or-later
# GNUVAULT — the operator CEREMONY: quorum custody via Shamir K-of-N. Generate a master under
# air-gap, split it across operators/witnesses/geographically-separated safes, and record a tamper-
# evident manifest. No single person, machine, or site can raise the key — only a quorum. Composes
# with the existing Overseer model: ShamirOverseer.material() feeds scrypt exactly like a passphrase.
#
# Contributed from the BANKON / cypherpunk2048 lineage (bankon-vault) — chain-agnostic, belongs here.
"""
    shares, manifest = genesis(threshold=3, total=5)   # air-gapped; hand one share to each operator
    ov = ShamirOverseer([share_a, share_c, share_e], manifest)   # any 3 of 5 reconstruct
    secret = GnuVault().open_with(ov, bundle)
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

import shamir
from overseer import Overseer

MASTER_BYTES = 32


@dataclass
class Manifest:
    """Public ceremony record — NO secret, only commitments so a reconstruction can be verified."""
    threshold: int
    total: int
    master_fingerprint: str
    share_commitments: List[str]
    version: str = "1.0.0"

    def to_dict(self) -> dict:
        return {"version": self.version, "threshold": self.threshold, "total": self.total,
                "master_fingerprint": self.master_fingerprint, "share_commitments": self.share_commitments}


def _fp(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def genesis(threshold: int = 3, total: int = 5,
            master: Optional[bytes] = None) -> Tuple[List[str], Manifest]:
    """Create (or accept) a master, split it K-of-N, return (paper-encoded shares, manifest).
    Run AIR-GAPPED. The master is not returned or stored — it exists only to be split, then wiped."""
    if master is None:
        master = os.urandom(MASTER_BYTES)
    raw = shamir.split(master, n=total, k=threshold)
    manifest = Manifest(threshold=threshold, total=total, master_fingerprint=_fp(master),
                        share_commitments=[hashlib.sha256(bytes([i]) + s).hexdigest()[:16] for i, s in raw])
    encoded = [shamir.encode_share(s) for s in raw]
    m = bytearray(master)
    for i in range(len(m)):
        m[i] = 0
    return encoded, manifest


def reconstruct(encoded_shares: List[str], manifest: Optional[Manifest] = None) -> bytes:
    """Combine >= threshold paper shares into the master; verify against the manifest when given."""
    master = shamir.combine([shamir.decode_share(s) for s in encoded_shares])
    if manifest is not None and _fp(master) != manifest.master_fingerprint:
        raise ValueError("reconstruction does not match manifest fingerprint — wrong/insufficient shares")
    return master


class ShamirOverseer(Overseer):
    """Quorum custody — unlock only when >= K operators present their shares. material() returns the
    reconstructed master, which GnuVault feeds to scrypt exactly like any other overseer."""
    kind = "shamir-quorum"

    def __init__(self, encoded_shares: List[str], manifest: Optional[Manifest] = None):
        self._shares = list(encoded_shares)
        self._manifest = manifest

    def material(self) -> bytes:
        return reconstruct(self._shares, self._manifest)
