"""Direct-mode tests for ScanQuote and its example consumer, QuoteEscrow. Scans are served from memory and the model's
answer is mocked, so these test the contract's own decisions: the check number, the scoring, the record's status."""

import hashlib
import json
import re
import sys
import unicodedata
import zlib
from datetime import datetime

import pytest

from tests.direct.conftest import (BOX, ESCROW_PATH, GEN, MIRROR, NOW, QUOTE, READER_PATH, SCAN, SHA, TEXT, URL, Reader,
                                   at, chunk, number_of, png, serve, to_hex)


@pytest.fixture
def r(direct_vm, direct_deploy, direct_alice):
    return Reader(direct_vm, direct_deploy, direct_alice)


@pytest.fixture(scope="module")
def pure():
    """The contract's plain functions, run without GenVM."""

    class Refused(Exception):
        pass

    source = open(READER_PATH).read()
    ns = dict(re=re, unicodedata=unicodedata, hashlib=hashlib, json=json, zlib=zlib, _Err=Refused, datetime=datetime)
    exec(source[source.index("FOUND, ABSENT, UNCLEAR"):source.index("def _pictures")], ns)
    ns["Refused"] = Refused
    return ns


# --- plain functions ---------------------------------------------------------------------------------------------


def test_spacing_case_punctuation_and_line_breaks_never_decide(pure):
    j = pure["joined"]
    assert j("for the Sum of £250,\npay-\nable") == j("FOR THE SUM OF 250 payable") == "forthesumof250payable"
    assert j("14^th & Doct[o]r") == "14thanddoctor"


def test_best_match_finds_the_quotes_place_in_a_longer_reading(pure):
    text, q = pure["joined"](TEXT), pure["joined"](QUOTE)
    edits, start, end = pure["best_match"](text, q)
    assert edits == 0 and text[start:end] == q
    near = text.replace("draught", "draugt")
    edits, start, end = pure["best_match"](near, q)
    assert edits == 1 and near[start:end] == q.replace("draught", "draugt")


@pytest.mark.parametrize("reading, verdict", [
    (TEXT, "FOUND"),
    (TEXT.replace("Draught", "Draugt").replace("payable", "payble"), "FOUND"),  # two misread letters
    (TEXT.replace("£250", "£280"), "ABSENT"),  # a close match whose number differs
    (TEXT.replace("£250", "£2500"), "ABSENT"),
    (TEXT.replace("£250", "£25"), "ABSENT"),
    ("Hertford June 28 I beg my respects to Mrs Samborski", "ABSENT"),  # another part of the letter
    (TEXT.replace("for the sum of £250 payable", "fr th sm f £250 pble"), "UNCLEAR"),  # too blurred to decide
    ("", "ABSENT"),
])
def test_score_reading(pure, reading, verdict):
    assert pure["score_reading"](reading, QUOTE)[0] == verdict


def test_score_reading_returns_the_matched_part(pure):
    v, score, part = pure["score_reading"](TEXT.replace("£250", "£280"), QUOTE)
    assert v == "ABSENT" and score > 950 and "280" in part


def test_every_cut_out_must_agree(pure):
    assert pure["both"](["FOUND", "FOUND"]) == "FOUND"
    assert pure["both"](["FOUND", "ABSENT"]) == "UNCLEAR"
    assert pure["both"](["ABSENT"]) == "ABSENT"


@pytest.mark.parametrize("status, verdict, after", [
    ("UNCLEAR", "FOUND", "FOUND"), ("UNCLEAR", "ABSENT", "ABSENT"), ("UNCLEAR", "UNCLEAR", "UNCLEAR"),
    ("FOUND", "FOUND", "FOUND"), ("FOUND", "UNCLEAR", "FOUND"), ("FOUND", "ABSENT", "CONFLICT"),
    ("ABSENT", "ABSENT", "ABSENT"), ("ABSENT", "UNCLEAR", "ABSENT"), ("ABSENT", "FOUND", "CONFLICT"),
    ("CONFLICT", "FOUND", "CONFLICT"), ("CONFLICT", "ABSENT", "CONFLICT"),
])
def test_next_status(pure, status, verdict, after):
    assert pure["next_status"](status, verdict) == after


def test_quote_limits(pure):
    with pytest.raises(pure["Refused"], match="letters and digits"):
        pure["check_quote"]("£250 paid")  # 7 letters and digits: could match by chance
    with pytest.raises(pure["Refused"], match="1 to 300"):
        pure["check_quote"]("a" * 301)
    with pytest.raises(pure["Refused"], match="1 to 300"):
        pure["check_quote"]("   ")
    assert pure["check_quote"]("  " + QUOTE + " ")[0] == QUOTE


@pytest.mark.parametrize("box, out", [("", ""), ("  ", ""), ("[1, 2, 3, 4]", "1,2,3,4"), ("10,20,300,40", "10,20,300,40")])
def test_box_forms(pure, box, out):
    assert pure["check_box"](box) == out


@pytest.mark.parametrize("box", ["1,2,3", "1,2,3,0", "a,b,c,d", "1,2,3,-4", "1,2,3,4,5"])
def test_bad_boxes(pure, box):
    with pytest.raises(pure["Refused"]):
        pure["check_box"](box)


def test_check_number_is_six_digits_from_the_hash(pure):
    n = pure["check_number"](SHA)
    assert n == number_of() and len(n) == 6


def test_seen_needs_the_number_one_digit_may_differ(pure):
    n = number_of()
    off_one = ("9" if n[2] != "9" else "8").join([n[:2], n[3:]])
    off_two = off_one[:4] + ("9" if off_one[4] != "9" else "8") + off_one[5:]
    assert pure["seen"](f"{n}\nhello", n) == "\nhello"
    assert pure["seen"](f"{n[:3]} {n[3:]}\nhello", n) == "\nhello"
    assert pure["seen"](f"{off_one}\nhello", n) == "\nhello"
    assert pure["seen"](f"{off_two}\nhello", n) is None
    assert pure["seen"]("hello", n) is None
    assert pure["seen"](f"{n}7\nhello", n) is None  # seven digits is another number


def test_cut_out_has_a_margin_and_stays_on_the_scan(pure):
    scan = pure["open_scan"](SCAN)
    w, h, rows = pure["cut"](scan, [100, 100, 800, 120], 8)
    assert (w, h) == (800 + 2 * 15, 120 + 2 * 15)
    w, h, _ = pure["cut"](scan, [0, 0, 100, 40], 2)
    assert (w, h) == (100 + 20, 40 + 20)  # margin cut at the edge
    with pytest.raises(pure["ScanError"], match="box_outside_scan"):
        pure["cut"](scan, [900, 100, 200, 100], 8)
    with pytest.raises(pure["ScanError"], match="box_too_tall"):
        pure["cut"](scan, [0, 0, 100, 400], 8)


def test_picture_is_a_plain_png_with_the_number_strip(pure):
    pic = pure["picture"](pure["open_scan"](SCAN), "123456")
    w, h, _ = pure["open_scan"](pic)
    assert w == 1000 and h > 1200


# --- reading a scan ----------------------------------------------------------------------------------------------


def test_the_whole_scan_says_the_quote(r):
    out = r.check()
    assert out["state"] == "ok" and out["verdict"] == "FOUND" and out["status"] == "FOUND"
    assert out["change"] == "UNCLEAR -> FOUND" and len(out["scores"]) == 1
    assert r.c.says(SHA, "", QUOTE) is True
    assert r.c.status_of(SHA, "", QUOTE) == "FOUND"
    rec = r.record()
    assert rec["readings"] == 1 and rec["found"] == 1 and rec["settled_at"] == NOW[:19]
    assert rec["last"]["matched"] == ["adraughtforthesumof250payabletendays"]
    assert r.stats() == {"records": 1, "readings": 1, "FOUND": 1, "ABSENT": 0, "UNCLEAR": 0, "CONFLICT": 0}


def test_a_box_is_read_as_two_cut_outs(r):
    out = r.check(box=BOX)
    assert out["verdict"] == "FOUND" and len(out["scores"]) == 2
    assert r.c.says(SHA, BOX, QUOTE) is True
    assert r.c.says(SHA, "", QUOTE) is False  # another box is another record
    assert r.c.says(SHA, "[100, 100, 800, 120]", QUOTE) is True  # the same box, written differently


def test_a_different_number_is_absent(r):
    out = r.check(reading=TEXT.replace("£250", "£280"))
    assert out["verdict"] == "ABSENT" and out["status"] == "ABSENT"
    assert r.c.says(SHA, "", QUOTE) is False


def test_a_quote_that_is_not_there_is_absent(r):
    assert r.check(quote="I beg my respects to Mrs Samborski")["status"] == "ABSENT"


def test_a_blurred_reading_is_unclear_and_settles_nothing(r):
    out = r.check(reading=TEXT.replace("for the sum of £250 payable", "fr th sm f £250 pble"))
    assert out["verdict"] == "UNCLEAR" and out["status"] == "UNCLEAR"
    assert r.record()["settled_at"] == "" and r.c.says(SHA, "", QUOTE) is False


def test_spelling_variants_of_one_quote_are_one_record(r):
    r.check()
    assert r.c.says(SHA, "", "A DRAUGHT for the sum of 250, payable ten days") is True
    assert r.stats()["records"] == 1


@pytest.mark.parametrize("serve_args, state", [
    (dict(sha="ab" * 32), "different_file"),
    (dict(status=404), "http_404"),
    (dict(number="000000"), "not_seen"),
])
def test_a_reading_that_cannot_decide_changes_nothing(r, serve_args, state):
    out = r.check(**serve_args)
    assert out["state"] == state and out["verdict"] == "UNCLEAR" and out["status"] == "UNCLEAR"


def test_other_files_are_refused_by_their_state(r, direct_vm):
    for body, state in [(b"GIF89a...", "not_a_png"), (png(tail=b"\x08\x02\0\0\0", raw=(b"\0" + b"\x80" * 30) * 10, w=10, h=10), "not_plain_grey")]:
        sha = hashlib.sha256(body).hexdigest()
        assert r.check(sha=sha, body=body)["state"] == state


def test_a_box_off_the_scan_is_refused_by_its_state(r):
    assert r.check(box="900,100,200,100")["state"] == "box_outside_scan"
    assert r.check(box="0,0,100,400", quote=QUOTE + " after sight")["state"] == "box_too_tall"


def test_any_url_serving_the_pinned_bytes_will_do(r):
    assert r.check(url=MIRROR)["status"] == "FOUND"
    assert r.record()["first_url"] == MIRROR


def test_the_model_never_sees_the_quote_or_the_number(r, direct_vm):
    direct_vm.clear_mocks()
    direct_vm.mock_web("^" + re.escape(URL) + "$", {"method": "GET", "response": {"status": 200, "headers": {}, "body": SCAN}})
    direct_vm.mock_llm(r"(?s).*Draught.*", "leaked")  # would only match if the prompt carried the quote
    direct_vm.mock_llm(rf"(?s).*{number_of()}.*", "leaked")  # nor may it carry the check number
    direct_vm.mock_llm(r"(?s)^The image has two parts.*transcription only\.$", f"{number_of()}\n{TEXT}")
    direct_vm.sender = r.who
    assert json.loads(r.c.check(URL, SHA, "", QUOTE))["status"] == "FOUND"


def test_one_reading_per_record_every_ten_minutes(r, direct_vm):
    r.check()
    with direct_vm.expect_revert("less than 10 minutes"):
        r.check()
    at(direct_vm, "2026-12-03T12:09:59Z")
    with direct_vm.expect_revert("less than 10 minutes"):
        r.check()
    at(direct_vm, "2026-12-03T12:10:00Z")
    assert r.check()["status"] == "FOUND"
    r.check(quote="I beg my respects to Mrs Samborski")  # another record has its own gap


def test_firm_readings_that_disagree_mark_a_conflict_for_good(r, direct_vm):
    r.check()
    at(direct_vm, "2026-12-03T12:10:00Z")
    out = r.check(reading=TEXT.replace("£250", "£280"))
    assert out["status"] == "CONFLICT" and out["change"] == "FOUND -> CONFLICT"
    assert r.c.says(SHA, "", QUOTE) is False
    at(direct_vm, "2026-12-03T12:20:00Z")
    assert r.check()["status"] == "CONFLICT"
    rec = r.record()
    assert (rec["found"], rec["absent"], rec["readings"]) == (2, 1, 3)
    assert r.stats() == {"records": 1, "readings": 3, "FOUND": 0, "ABSENT": 0, "UNCLEAR": 0, "CONFLICT": 1}


def test_an_unclear_reading_leaves_a_firm_record_alone(r, direct_vm):
    r.check()
    at(direct_vm, "2026-12-03T12:10:00Z")
    out = r.check(number="000000")
    assert out["state"] == "not_seen" and out["status"] == "FOUND" and out["change"] == "FOUND"
    assert r.c.says(SHA, "", QUOTE) is True


def test_an_unclear_record_can_still_be_settled(r, direct_vm):
    r.check(status=503)
    at(direct_vm, "2026-12-03T12:10:00Z")
    assert r.check()["change"] == "UNCLEAR -> FOUND"
    assert r.stats()["UNCLEAR"] == 0 and r.stats()["FOUND"] == 1


@pytest.mark.parametrize("args, why", [
    ((URL, "xyz", "", QUOTE), "sha256 must be"),
    ((URL, SHA, "1,2,3", QUOTE), "box must be"),
    ((URL, SHA, "", "short"), "letters and digits"),
    (("http://scans.example.org/a.png", SHA, "", QUOTE), "https URL"),
    (("https://", SHA, "", QUOTE), "https URL"),
])
def test_bad_input_is_refused(r, direct_vm, args, why):
    serve(direct_vm)
    with direct_vm.expect_revert(why):
        r.c.check(*args)


def test_readings_and_lists(r, direct_vm):
    r.check()
    at(direct_vm, "2026-12-03T12:10:00Z")
    r.check(number="000000")
    r.check(quote="I beg my respects to Mrs Samborski")
    key = r.record()["key"]
    rs = json.loads(r.c.list_readings(key, 0, 25))
    assert rs["total"] == 2 and [x["state"] for x in rs["readings"]] == ["not_seen", "ok"]  # newest first
    assert rs["readings"][1]["by"].lower() == to_hex(r.who).lower()
    assert json.loads(r.c.list_readings(key, 1, 1))["readings"][0]["n"] == 0
    assert json.loads(r.c.list_readings("nope", 0, 5))["total"] == 0
    recs = json.loads(r.c.list_records(0, 100))
    assert recs["total"] == 2 and [x["status"] for x in recs["records"]] == ["FOUND", "ABSENT"]
    assert json.loads(r.c.records_of_scan(SHA.upper(), 0, 25))["total"] == 2
    assert json.loads(r.c.records_of_scan("ab" * 32, 0, 25))["total"] == 0
    assert json.loads(r.c.get_record_by_key(key))["quote"] == QUOTE
    assert r.c.get_record(SHA, "", "never read, never recorded") == "null"
    assert r.c.status_of(SHA, "", "never read, never recorded") == "NONE"
    assert r.c.says("bad", "", QUOTE) is False


# --- the example consumer ----------------------------------------------------------------------------------------


class FakeReader:
    """Stands in for ScanQuote behind gl.get_contract_at: direct mode cannot call another contract."""

    def __init__(self):
        self.found = set()
        self.calls = []

    def view(self):
        return self

    def says(self, sha256, box, quote):
        self.calls.append((sha256, box, quote))
        return (sha256, box, quote) in self.found


class Escrow:
    def __init__(self, vm, c, fake, payer, payee, other):
        self.vm, self.c, self.fake = vm, c, fake
        self.payer, self.payee, self.other = payer, payee, other
        self.locked = 0

    def create(self, amount=GEN, minutes=60, quote=QUOTE, box=BOX, who=None):
        self.vm.sender, self.vm.value = who or self.payer, amount
        try:
            out = self.c.create(to_hex(self.payee), SHA, box, quote, minutes, "the £250 draught")
        finally:
            self.vm.value = 0
        self.locked += amount
        self.books()
        return int(out)

    def call(self, who, name, *args):
        self.vm.sender = who
        out = getattr(self.c, name)(*args)
        self.books()
        return out

    def fails(self, who, name, *args, why):
        self.vm.sender = who
        before = self.c.totals()
        with self.vm.expect_revert(why):
            getattr(self.c, name)(*args)
        assert self.c.totals() == before

    def books(self):
        t = json.loads(self.c.totals())
        assert int(t["held"]) + int(t["owed"]) + int(t["paid_out"]) == self.locked
        return t

    def get(self, n=0):
        return json.loads(self.c.get_escrow(n))


@pytest.fixture
def esc(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie, monkeypatch):
    fake = FakeReader()
    at(direct_vm, NOW)
    direct_vm.sender = direct_alice
    c = direct_deploy(ESCROW_PATH, "0x" + "ab" * 20)
    gl = sys.modules["genlayer.gl"] if "genlayer.gl" in sys.modules else sys.modules["genlayer"].gl
    monkeypatch.setattr(gl, "get_contract_at", lambda addr: fake, raising=False)
    return Escrow(direct_vm, c, fake, direct_alice, direct_bob, direct_charlie)


def test_escrow_is_released_only_when_the_scan_says_the_quote(esc):
    n = esc.create()
    e = esc.get(n)
    assert e["state"] == "open" and e["amount"] == str(GEN) and e["refund_after"].startswith("2026-12-03T13:00:00")
    esc.fails(esc.other, "release", n, why="does not say")
    assert esc.fake.calls[-1] == (SHA, BOX, QUOTE)
    esc.fake.found.add((SHA, BOX, QUOTE))
    assert esc.call(esc.other, "release", n) == str(GEN)  # anyone may release
    assert esc.get(n)["state"] == "released"
    assert esc.c.owed_to(to_hex(esc.payee)) == str(GEN)
    esc.fails(esc.other, "release", n, why="escrow is released")
    assert esc.call(esc.payee, "withdraw") == str(GEN)
    esc.fails(esc.payee, "withdraw", why="Nothing to withdraw")
    assert esc.books() == {"held": "0", "owed": "0", "paid_out": str(GEN)}
    assert esc.c.get_reader().lower() == "0x" + "ab" * 20


def test_escrow_refund_waits_for_the_deadline_and_the_payer(esc, direct_vm):
    n = esc.create(minutes=60)
    esc.fails(esc.payer, "refund", n, why="the payee has until 2026-12-03T13:00:00")
    at(direct_vm, "2026-12-03T13:00:00Z")
    esc.fails(esc.other, "refund", n, why="only the payer")
    esc.fake.found.add((SHA, BOX, QUOTE))
    esc.fails(esc.payer, "refund", n, why="release it to the payee")
    esc.fake.found.clear()
    assert esc.call(esc.payer, "refund", n) == str(GEN)
    assert esc.get(n)["state"] == "refunded"
    esc.fake.found.add((SHA, BOX, QUOTE))
    esc.fails(esc.other, "release", n, why="escrow is refunded")
    assert esc.call(esc.payer, "withdraw") == str(GEN)


def test_a_late_release_still_wins_until_the_payer_refunds(esc, direct_vm):
    n = esc.create(minutes=10)
    at(direct_vm, "2026-12-04T12:00:00Z")
    esc.fake.found.add((SHA, BOX, QUOTE))
    assert esc.call(esc.other, "release", n) == str(GEN)


@pytest.mark.parametrize("kwargs, why", [
    (dict(amount=0), "send the GEN"),
    (dict(minutes=5), "minutes must be"),
    (dict(quote=""), "quote must be"),
])
def test_escrow_create_is_checked(esc, kwargs, why):
    esc.vm.sender, esc.vm.value = esc.payer, kwargs.pop("amount", GEN)
    args = dict(minutes=60, quote=QUOTE)
    args.update(kwargs)
    with esc.vm.expect_revert(why):
        esc.c.create(to_hex(esc.payee), SHA, BOX, args["quote"], args["minutes"], "")
    esc.vm.value = 0


def test_escrow_create_checks_payee_and_hash(esc):
    esc.vm.sender, esc.vm.value = esc.payer, GEN
    with esc.vm.expect_revert("payee must be"):
        esc.c.create("bob", SHA, BOX, QUOTE, 60, "")
    with esc.vm.expect_revert("sha256 must be"):
        esc.c.create(to_hex(esc.payee), "abc", BOX, QUOTE, 60, "")
    esc.vm.value = 0


def test_escrows_are_listed_and_kept_apart(esc):
    a = esc.create(amount=GEN)
    b = esc.create(amount=GEN // 2, quote="I beg my respects to Mrs Samborski", box="")
    esc.fake.found.add((SHA, BOX, QUOTE))
    esc.call(esc.other, "release", a)
    esc.fails(esc.other, "release", b, why="does not say")
    lst = json.loads(esc.c.list_escrows(0, 25))
    assert lst["total"] == 2 and [e["state"] for e in lst["escrows"]] == ["released", "open"]
    assert esc.books() == {"held": str(GEN // 2), "owed": str(GEN), "paid_out": "0"}
    esc.fails(esc.other, "release", 7, why="no such escrow")
    assert esc.c.get_escrow(7) == "null"
