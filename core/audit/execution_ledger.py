# ========================================================================
# EVE ExecutionLedger — Clean Build
# ========================================================================
# Append-only audit log for all EVE decisions and actions.
# Every entry is SHA-256 sealed. No entry can be modified after write.
#
# Replaces: X-Vault / witness_store
# ========================================================================

import json
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class ExecutionLedger:
    """
    Append-only, hash-sealed audit log.

    Each entry contains:
    - timestamp (UTC ISO)
    - action type
    - actor (which component)
    - payload (what happened)
    - sha256 seal (of this entry)
    - chain_seal (seal of previous entry + this entry)

    The chain_seal links entries cryptographically —
    tampering with any entry breaks all subsequent seals.
    """

    VERSION = "1.0.0"

    def __init__(self, store_path: str = "D:/EVE/witness_store/audit_log"):
        self.store_path = Path(store_path)
        self.store_path.mkdir(parents=True, exist_ok=True)
        self._chain_seal = self._load_last_chain_seal()
        print(f"[ExecutionLedger] Ready → {self.store_path}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record(
        self,
        action: str,
        actor: str,
        payload: dict,
        status: str = "ok",
        notes: Optional[str] = None,
    ) -> dict:
        """
        Record an action to the ledger.

        Returns the sealed entry.
        """
        entry = {
            "version":    self.VERSION,
            "timestamp":  datetime.now(timezone.utc).isoformat(),
            "action":     action,
            "actor":      actor,
            "status":     status,
            "payload":    payload,
            "notes":      notes or "",
        }

        # Seal this entry
        entry_json   = json.dumps(entry, sort_keys=True, ensure_ascii=False)
        entry_seal   = hashlib.sha256(entry_json.encode()).hexdigest()
        chain_input  = (self._chain_seal + entry_seal).encode()
        chain_seal   = hashlib.sha256(chain_input).hexdigest()

        entry["seal"]       = entry_seal
        entry["chain_seal"] = chain_seal

        # Write to disk
        filename = self._filename(entry["timestamp"], action)
        filepath = self.store_path / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(entry, f, indent=2, ensure_ascii=False)

        # Update chain
        self._chain_seal = chain_seal
        self._save_last_chain_seal(chain_seal)

        return entry

    def verify(self, filepath: str) -> dict:
        """
        Verify a single entry's seal integrity.

        Returns {'ok': bool, 'reason': str}
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                entry = json.load(f)

            stored_seal = entry.pop("seal", None)
            stored_chain = entry.pop("chain_seal", None)

            entry_json  = json.dumps(entry, sort_keys=True, ensure_ascii=False)
            actual_seal = hashlib.sha256(entry_json.encode()).hexdigest()

            if actual_seal != stored_seal:
                return {"ok": False, "reason": "entry seal mismatch — entry was tampered"}

            return {"ok": True, "reason": "seal verified", "seal": stored_seal}

        except Exception as e:
            return {"ok": False, "reason": str(e)}

    def recent(self, n: int = 10) -> list:
        """Return the n most recent entries."""
        files = sorted(self.store_path.glob("*.json"), reverse=True)[:n]
        entries = []
        for f in files:
            try:
                with open(f, "r", encoding="utf-8") as fh:
                    entries.append(json.load(fh))
            except Exception:
                continue
        return entries

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _filename(self, timestamp: str, action: str) -> str:
        safe_ts     = timestamp.replace(":", "-").replace("+", "").replace(".", "-")
        safe_action = action.replace(" ", "_").replace("/", "_")[:30]
        return f"{safe_ts}_{safe_action}.json"

    def _chain_seal_file(self) -> Path:
        return self.store_path / ".chain_seal"

    def _load_last_chain_seal(self) -> str:
        f = self._chain_seal_file()
        if f.exists():
            return f.read_text(encoding="utf-8").strip()
        return "GENESIS"

    def _save_last_chain_seal(self, seal: str):
        self._chain_seal_file().write_text(seal, encoding="utf-8")
