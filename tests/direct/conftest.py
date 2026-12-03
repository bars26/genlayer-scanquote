"""Shared helpers for the direct-mode tests: scans are served from memory, and the model answers what each test says."""

import hashlib
import json
import re
import sys
import zlib

READER_PATH = "contracts/scan_quote.py"
ESCROW_PATH = "contracts/quote_escrow.py"
GEN = 10**18
NOW = "2026-12-03T12:00:00Z"
URL = "https://scans.example.org/letter.png"
MIRROR = "https://mirror.example.net/copy.png"

TEXT = """Revd Sir The sincere disposition I feel to give every possible assistance to her Majestys service and the
full confidence I have in your honor will not suffer me to remain a moment in suspence about supplying you with the
Money you have occasion for I therefore enclose a Draught for the sum of £250 payable ten Days after sight and shall
be very easy about taking a proper acknowledgement when I can have the pleasure of seeing you"""
QUOTE = "a Draught for the sum of £250 payable ten Days"
BOX = "100,100,800,120"


def chunk(kind, data):
    return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")


def png(w=1000, h=1200, raw=None, tail=b"\x08\0\0\0\0", shade=200):
    raw = (b"\0" + bytes([shade]) * w) * h if raw is None else raw
    head = w.to_bytes(4, "big") + h.to_bytes(4, "big") + tail
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


SCAN = png()
SHA = hashlib.sha256(SCAN).hexdigest()


def number_of(body=SCAN):
    """The check number the contract draws on pictures of this scan."""
    return str(100_000 + int(hashlib.sha256(body).hexdigest()[:12], 16) % 900_000)


def to_hex(addr):
    if hasattr(addr, "as_hex"):
        return addr.as_hex
    from genlayer.py.types import Address
    return Address(addr).as_hex


def at(vm, ts):
    vm.warp(ts)
    raw = getattr(sys.modules.get("genlayer.gl"), "message_raw", None)
    if isinstance(raw, dict):
        raw["datetime"] = ts


def serve(vm, reading=TEXT, url=URL, body=SCAN, status=200, number=None):
    """Serve `body` at `url` and make every model answer with the check number (or `number`) and `reading`."""
    vm.clear_mocks()
    vm.mock_web("^" + re.escape(url) + "$", {"method": "GET", "response": {"status": status, "headers": {}, "body": body}})
    vm.mock_llm(r"(?s).*", f"{number_of(body) if number is None else number}\n{reading}")


class Reader:
    """A deployed ScanQuote. check() serves the scan first and returns the parsed result."""

    def __init__(self, vm, deploy, who):
        self.vm, self.who = vm, who
        at(vm, NOW)
        vm.sender = who
        self.c = deploy(READER_PATH)

    def check(self, quote=QUOTE, box="", sha=SHA, url=URL, reading=TEXT, **serve_args):
        serve(self.vm, reading=reading, url=url, **serve_args)
        self.vm.sender = self.who
        return json.loads(self.c.check(url, sha, box, quote))

    def record(self, quote=QUOTE, box="", sha=SHA):
        return json.loads(self.c.get_record(sha, box, quote))

    def stats(self):
        return json.loads(self.c.stats())
