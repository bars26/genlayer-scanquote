# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""QuoteEscrow: an example consumer of ScanQuote.

A payer locks GEN for a payee until a pinned scan says the agreed words: a delivery note that says "received in good
order", a certificate with a name and a number, a letter that confirms a sum. Anyone can release the escrow once
ScanQuote's record for that scan, box and quote is FOUND; the payer can take it back after the deadline if it is not.
The escrow never reads a scan itself: it trusts one deterministic view of the reader contract, so every call here is an
ordinary transaction. Payments are credited, and GEN leaves only through withdraw(), to the caller."""

import json
import re
from datetime import datetime, timedelta

from genlayer import *

_Err = gl.vm.UserError
_LIST_MAX = 25
_MIN_MINUTES, _MAX_MINUTES = 10, 60 * 24 * 365

OPEN, RELEASED, REFUNDED = "open", "released", "refunded"


@gl.evm.contract_interface
class _Wallet:
    """A plain wallet: only receives GEN through an external (EthSend) message."""

    class View:
        pass

    class Write:
        pass


class QuoteEscrow(gl.Contract):
    reader: Address  # the ScanQuote contract
    escrows: TreeMap[str, str]  # "n" -> JSON escrow
    owed: TreeMap[str, u256]  # address -> GEN credited, waiting for withdraw()
    count: u256
    held: u256  # GEN in open escrows
    owed_total: u256
    paid_out: u256

    def __init__(self, reader: str):
        self.reader = Address(reader)
        self.count = self.held = self.owed_total = self.paid_out = u256(0)

    def _says(self, e: dict) -> bool:
        """The one place this contract asks the reader: a deterministic view call."""
        return bool(gl.get_contract_at(self.reader).view().says(e["sha256"], e["box"], e["quote"]))

    def _now(self) -> str:
        return str(gl.message_raw["datetime"])[:19]

    def _get(self, escrow_id) -> dict:
        k = str(int(escrow_id)) if str(escrow_id).isdigit() else ""
        if k not in self.escrows:
            raise _Err("no such escrow")
        return json.loads(self.escrows[k])

    def _close(self, e: dict, to: str, state: str) -> None:
        amount = int(e["amount"])
        self.owed[to] = u256(int(self.owed.get(to, u256(0))) + amount)
        self.owed_total = u256(int(self.owed_total) + amount)
        self.held = u256(int(self.held) - amount)
        e.update({"state": state, "closed_at": self._now(), "closed_by": gl.message.sender_address.as_hex})
        self.escrows[str(e["n"])] = json.dumps(e)

    @gl.public.write.payable
    def create(self, payee: str, sha256: str, box: str, quote: str, minutes: int, note: str) -> str:
        """Lock the GEN sent for `payee` until ScanQuote finds `quote` in the scan `sha256` (in `box`, '' for the whole
        scan). After `minutes` the payer may take it back if it has not been released."""
        amount = int(gl.message.value)
        if amount <= 0:
            raise _Err("send the GEN to lock")
        if not re.fullmatch(r"0x[0-9a-fA-F]{40}", str(payee or "").strip()):
            raise _Err("payee must be an address")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", str(sha256 or "").strip()):
            raise _Err("sha256 must be 64 hex digits")
        q = str(quote or "").strip()
        if not 1 <= len(q) <= 300:
            raise _Err("quote must be 1 to 300 characters")
        m = int(minutes)
        if not _MIN_MINUTES <= m <= _MAX_MINUTES:
            raise _Err(f"minutes must be {_MIN_MINUTES} to {_MAX_MINUTES}")
        n = int(self.count)
        now = self._now()
        e = {"n": n, "payer": gl.message.sender_address.as_hex, "payee": Address(payee.strip()).as_hex,
             "amount": str(amount), "sha256": sha256.strip().lower(), "box": str(box or "").strip(), "quote": q,
             "note": str(note or "")[:200], "created_at": now,
             "refund_after": (datetime.fromisoformat(now) + timedelta(minutes=m)).isoformat(), "state": OPEN}
        self.escrows[str(n)] = json.dumps(e)
        self.count = u256(n + 1)
        self.held = u256(int(self.held) + amount)
        return str(n)

    @gl.public.write
    def release(self, escrow_id: int) -> str:
        """Anyone: pay the payee once ScanQuote says the scan holds the quote."""
        e = self._get(escrow_id)
        if e["state"] != OPEN:
            raise _Err(f"escrow is {e['state']}")
        if not self._says(e):
            raise _Err("ScanQuote does not say the scan holds this quote: check it there first")
        self._close(e, e["payee"].lower(), RELEASED)
        return e["amount"]

    @gl.public.write
    def refund(self, escrow_id: int) -> str:
        """The payer, after the deadline: take the GEN back if the scan has not been shown to hold the quote."""
        e = self._get(escrow_id)
        if e["state"] != OPEN:
            raise _Err(f"escrow is {e['state']}")
        if gl.message.sender_address.as_hex.lower() != e["payer"].lower():
            raise _Err("only the payer can take it back")
        if self._now() < e["refund_after"][:19]:
            raise _Err(f"the payee has until {e['refund_after'][:19]} UTC")
        if self._says(e):
            raise _Err("ScanQuote says the scan holds the quote: release it to the payee")
        self._close(e, e["payer"].lower(), REFUNDED)
        return e["amount"]

    @gl.public.write
    def withdraw(self) -> str:
        """Send the caller everything credited to them."""
        sender = gl.message.sender_address
        key = sender.as_hex.lower()
        amount = int(self.owed.get(key, u256(0)))
        if amount == 0:
            raise _Err("Nothing to withdraw")
        self.owed[key] = u256(0)
        self.owed_total = u256(int(self.owed_total) - amount)
        self.paid_out = u256(int(self.paid_out) + amount)
        _Wallet(sender).emit_transfer(value=u256(amount))
        return str(amount)

    @gl.public.view
    def get_escrow(self, escrow_id: int) -> str:
        k = str(int(escrow_id))
        return self.escrows.get(k, "null")

    @gl.public.view
    def list_escrows(self, start: int, limit: int) -> str:
        total = int(self.count)
        a = max(0, int(start))
        b = min(total, a + max(0, min(int(limit), _LIST_MAX)))
        return json.dumps({"total": total, "next": b, "escrows": [json.loads(self.escrows[str(i)]) for i in range(a, b)]})

    @gl.public.view
    def owed_to(self, who: str) -> str:
        return str(int(self.owed.get(str(who).strip().lower(), u256(0))))

    @gl.public.view
    def totals(self) -> str:
        """held + owed + paid out = everything ever locked."""
        return json.dumps({"held": str(int(self.held)), "owed": str(int(self.owed_total)), "paid_out": str(int(self.paid_out))})

    @gl.public.view
    def get_reader(self) -> str:
        return self.reader.as_hex
