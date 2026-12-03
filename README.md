# ScanQuote

**Does this scan say this? GenLayer validators read a hash-pinned image without being shown the quote, and plain code
decides. Other contracts ask `says(sha256, box, quote)`.**

Contracts keep running into documents that exist only as pictures: a signed delivery note, a stamped certificate, a
receipt, a page of an archive letter. Whoever submits the picture also says what it says, and a contract cannot check.
Asking a model "does this image say X?" is no better: the question itself steers the answer, and text written in the
image can talk to the model. ScanQuote never asks that question.

- **The scan is pinned by its SHA-256.** Any URL serving those exact bytes will do, and nobody can swap the file.
- **The model reads blind.** Every validator has the image transcribed by a vision model whose prompt never holds the
  quote. Nothing in the quote can steer it, and an image saying "answer FOUND" has nothing to aim at.
- **A number drawn on every picture proves the model saw it.** Six digits from the scan's hash, drawn in a strip above
  the scan and never written in the prompt. An answer that does not start with them changes nothing.
- **Code compares.** It finds the quote's best place in each reading, ignoring spacing, case and punctuation. Letters
  may differ a little (handwriting); **numbers must match exactly**, so a reading of "£280" where the quote says "£250"
  is `ABSENT`, not a near miss.
- **A box is read twice.** With a box, validators read a narrow and a wide cut-out of that part of the scan, and both
  must agree. The margin is never tight, so a box cannot be cut around half a word.
- **A record settles once.** The scan cannot change, so neither should the answer: the first firm reading settles a
  record, an unclear one changes nothing, and a later firm reading that disagrees marks it `CONFLICT` for good.

This is the reading core of [PageScribe](https://github.com/bars26/genlayer-pagescribe) (paid transcription of archive
scans), taken out as a contract any other contract can call.

## Live run

Both contracts on GenLayer Studio, run on 3 December 2026 against three real 18th-century letters, pinned by SHA-256.
Every call is in [docs/REPRODUCTION.md](docs/REPRODUCTION.md). ScanQuote:
[`0x7c20a4A148C974280f6CA7372b200aFdbB67c7B6`](https://explorer-studio.genlayer.com/address/0x7c20a4A148C974280f6CA7372b200aFdbB67c7B6),
QuoteEscrow:
[`0x40a39975882651BcC43b224BbabE9869Ca2f5470`](https://explorer-studio.genlayer.com/address/0x40a39975882651BcC43b224BbabE9869Ca2f5470).
Their deployed code is identical to this repository (`node scripts/verify-code.mjs <address> [file]`).

| Scan, box, quote | Scores | Result |
|---|---|---|
| Dimsdale 1777, the sum's line (`120,525,1030,150`), "for the sum of £250 payable ten Days" | 1000 / 1000 | **Found** |
| Same line, "… £280 …" | 965 / 965 | Absent: a close match, but the number is 250 |
| Same line, a quote from another line of the letter | 286 / 286 | Absent |
| Dimsdale, whole page, "I therefore enclose a Draught for the sum of £250" | 975 | **Found** |
| Hawkins 1794, whole page, "John Hawkins Dorchester Feby 8th 1794" (read as "Febry") | 969 | **Found** |
| Hawkins, whole page, "… 1795" | 969 | Absent: the year differs |
| Brocklesby 1746/7, whole page, "I gave these two birds to two cats" | 1000 | **Found** |
| Brocklesby's scan served for Dimsdale's hash | — | Unchanged: `different_file` |
| QuoteEscrow: 0.5 GEN on the £250 line | | Released to the payee |
| QuoteEscrow: 0.3 GEN on the £280 line, 10 minutes | | Release refused; refund refused before the deadline; refunded after |
| Withdrawals | | Contract balance 0 = held 0 + owed 0; 0.8 GEN paid out |
| The £250 line read again, ten minutes later ("£" read as "l") | 965 / 965 | Still found: one more confirmation |

`stats()` after the run: 8 records, 10 readings; 4 found, 3 absent, 1 unclear (the wrong file), no conflicts. The
model never saw a quote: each line above was decided by code comparing the quote with a blind transcription.

## Contract

[`contracts/scan_quote.py`](contracts/scan_quote.py)

| Call | Who | What happens |
|---|---|---|
| `check(url, sha256, box, quote)` | anyone | Validators fetch `url`, check its SHA-256, read it (or two cut-outs of `box`) blind and record whether it says `quote`. One reading per record every ten minutes. |
| `says(sha256, box, quote)` | view | `true` only if the record is `FOUND`. |
| `status_of(sha256, box, quote)` | view | `FOUND`, `ABSENT`, `UNCLEAR`, `CONFLICT`, or `NONE` if never read. |
| `get_record(sha256, box, quote)` | view | Status, counts of each verdict, when it settled, the last reading's scores and the part of the reading that matched. |
| `list_readings(key, start, limit)` | view | Every reading of one record, newest first: who asked, which URL, state, verdict, scores. |
| `list_records(start, limit)` / `records_of_scan(sha256, start, limit)` | view | All records, or one scan's, at most 25 at a time. |
| `stats()` | view | Records, readings and how many records are in each status (kept as counters, no loops). |

`box` is `""` for the whole scan or `x,y,w,h` in pixels (a box at most 30% of the scan's height). `quote` is 12 to 120
letters and digits: shorter quotes could match by chance. Spacing, case, punctuation and line breaks never decide, so
"for the sum of £250" and "FOR THE SUM OF 250" are the same record.

### One reading

| Step | Decided by |
|---|---|
| Fetch the URL; its SHA-256 must be the pinned one | code (`different_file`, `http_404`, … otherwise) |
| Open it: a plain 8-bit greyscale PNG, at most 4 MB and 4 megapixels | code (`not_plain_grey`, `too_large`, …) |
| Cut the box out twice, with a margin of 1/8 and 1/2 of its height | code (`box_outside_scan`, `box_too_tall`) |
| Draw the check number above each picture | code |
| Transcribe each picture; the prompt never holds the quote | model |
| The answer must start with the check number (one digit may differ), else one more try | code (`not_seen`) |
| Find the quote's best place in the reading: score = 1000 − 1000 × edits / letters | code |
| `FOUND` at 850 or more with exactly the quote's digits; `ABSENT` below 600, or a close match with other digits; `UNCLEAR` between | code |
| With a box, both cut-outs must give the same verdict, else `UNCLEAR` | code |

Validators agree when they fetched the same pictures and reach the same verdict. A leader's `UNCLEAR`, which settles
nothing, is also accepted when every score is within 100 of the validator's own.

### What a reading does to a record

| Record is | Reading | Record becomes |
|---|---|---|
| any | `UNCLEAR` (or the scan could not be read) | unchanged |
| `UNCLEAR` (new) | `FOUND` / `ABSENT` | `FOUND` / `ABSENT` |
| `FOUND` / `ABSENT` | the same verdict | unchanged, one more confirmation |
| `FOUND` / `ABSENT` | the other verdict | `CONFLICT`, for good |

### Using it from another contract

```python
reader = gl.get_contract_at(Address(SCAN_QUOTE))
if not reader.view().says(sha256, "120,525,1030,150", "for the sum of £250 payable ten Days"):
    raise gl.vm.UserError("the scan does not say that")
```

[`QuoteEscrow`](contracts/quote_escrow.py) does exactly this: a payer locks GEN for a payee until a scan says the agreed
words. Anyone can `release` it once ScanQuote says so; the payer can `refund` it after the deadline if it does not. The
escrow never reads a scan itself, so its calls are ordinary transactions, and GEN leaves it only through `withdraw()`.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/genvm-lint check contracts/scan_quote.py
.venv/bin/genvm-lint check contracts/quote_escrow.py
.venv/bin/python -m pytest tests/direct -q        # 68 tests, scans and model mocked
```

Deploy and run the demo against Studio:

```bash
npm install
node scripts/deploy.mjs contracts/scan_quote.py                      # prints ScanQuote's address
node scripts/deploy.mjs contracts/quote_escrow.py <scanquote address> # the example consumer
node scripts/demo.mjs <scanquote> <escrow>
node scripts/reproduction.mjs                                         # docs/REPRODUCTION.md
```

## Limits

- **Plain greyscale PNGs only.** The contract cuts and draws on the image itself, so it accepts one simple format.
  Convert a scan before pinning it (the demo scans were converted once and are served as they are).
- **A quote, not a meaning.** It answers whether these words are written there, not whether a document is genuine or
  what it means. A forged receipt that says the words is `FOUND`.
- **The reading is a model's.** A hard hand or a faint scan gives `UNCLEAR`, which settles nothing; a model that misreads
  a digit in both cut-outs gives a wrong `ABSENT`, and a later correct reading turns the record into `CONFLICT`, never
  into a quiet flip.
- **The scan is public.** Validators must be able to fetch it, so do not pin documents that should stay private.
- **Studio only** so far; readings cost the caller's transaction fees.

## Credits

Built with GenLayer Studio, genlayer-js and genlayer-testing-suite. The scan handling and the check number come from
[PageScribe](https://github.com/bars26/genlayer-pagescribe).

The demo reads the three letters PageScribe hosts. They come from [Wellcome Collection](https://wellcomecollection.org),
which marks them with the Public Domain Mark: [Richard Brocklesby, 1746/7](https://wellcomecollection.org/works/en6272rk),
[John Hawkins, 1794 (reproduction)](https://wellcomecollection.org/works/c4mxcczt) and
[Thomas Dimsdale, 1777](https://wellcomecollection.org/works/bv28mhhh), scaled down and converted to grey. ScanQuote is
not affiliated with or endorsed by Wellcome Collection.

MIT licensed, see [LICENSE](LICENSE). The licence does not cover the scans.
