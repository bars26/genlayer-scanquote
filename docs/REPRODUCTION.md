# Live run

Run by `scripts/demo.mjs` on GenLayer Studio with throwaway accounts: **scout** asks for readings, **payer** and **payee** use the example escrow.
ScanQuote: [`0x7c20a4A148C974280f6CA7372b200aFdbB67c7B6`](https://explorer-studio.genlayer.com/address/0x7c20a4A148C974280f6CA7372b200aFdbB67c7B6). QuoteEscrow: [`0x40a39975882651BcC43b224BbabE9869Ca2f5470`](https://explorer-studio.genlayer.com/address/0x40a39975882651BcC43b224BbabE9869Ca2f5470).
To compare their code with this repository: `node scripts/verify-code.mjs 0x7c20a4A148C974280f6CA7372b200aFdbB67c7B6` and `node scripts/verify-code.mjs 0x40a39975882651BcC43b224BbabE9869Ca2f5470 contracts/quote_escrow.py`. The run comes from [`demo-run.json`](demo-run.json).

## Dimsdale, the sum's line: says £250

2026-12-03 17:31 UTC. `{"status":"FOUND","state":"ok","verdict":"FOUND","scores":[1000,1000],"matched":["forthesumof250payabletendays","forthesumof250payabletendays"],"change":"UNCLEAR -> FOUND"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/dimsdale.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fe…` | ACCEPTED / SUCCESS | {"key": "75e1d3b965c008133d0d675b9e776fc2fcc7c35081a0c345f03e11a831360424", "state": "ok", "verdict": "FOUND", "status": "FOUND", "scores": [1000, 1000], "change": "UNCLEAR -> FOUND"} | [0xf1e482a0…](https://explorer-studio.genlayer.com/tx/0xf1e482a0f37683e28c5d2ed67326f7a7de4b24070757385473846ed5049b8d50) |

## Dimsdale, the same line: does not say £280

2026-12-03 17:32 UTC. `{"status":"ABSENT","state":"ok","verdict":"ABSENT","scores":[965,965],"matched":["forthesumof250payabletendays","forthesumof250payabletendays"],"change":"UNCLEAR -> ABSENT"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/dimsdale.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fe…` | ACCEPTED / SUCCESS | {"key": "fab26286340d719fdc1c39221f74c972768de233e7d1a8737ddc1dd2ea351a62", "state": "ok", "verdict": "ABSENT", "status": "ABSENT", "scores": [965, 965], "change": "UNCLEAR -> ABSENT"} | [0xab8e49a4…](https://explorer-studio.genlayer.com/tx/0xab8e49a4497025e8a3e904fd92375920cccbee85b7527b428da9793a800e3ca1) |

## Dimsdale, the same line: does not hold a quote from another line

2026-12-03 17:33 UTC. `{"status":"ABSENT","state":"ok","verdict":"ABSENT","scores":[286,286],"matched":["bletendaysaftersi","eforeencloseadr"],"change":"UNCLEAR -> ABSENT"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/dimsdale.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fe…` | ACCEPTED / SUCCESS | {"key": "246e1235fbfdbccbbcd45b69d8552d0fefa302be8e77e407d33d75b36942771c", "state": "ok", "verdict": "ABSENT", "status": "ABSENT", "scores": [286, 286], "change": "UNCLEAR -> ABSENT"} | [0x7dd68dca…](https://explorer-studio.genlayer.com/tx/0x7dd68dcaf5abb2da675044b4baf3fd397536553a9c148b00f68959bf63b15718) |

## Dimsdale, whole page: says the draught sentence

2026-12-03 17:35 UTC. `{"status":"FOUND","state":"ok","verdict":"FOUND","scores":[975],"matched":["thereforeencloseadraughtforthesumof250"],"change":"UNCLEAR -> FOUND"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/dimsdale.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fe…` | ACCEPTED / SUCCESS | {"key": "ac53b81f0ee96194f85116f48a1c04babf95231f0ff469b3f7dc91e83dba25c7", "state": "ok", "verdict": "FOUND", "status": "FOUND", "scores": [975], "change": "UNCLEAR -> FOUND"} | [0x8d3eeb05…](https://explorer-studio.genlayer.com/tx/0x8d3eeb05ab9364b52a11e20aaed9e3bf801ffa4d7f555022323115ecd1a48575) |

## Hawkins, whole page: dated Feby 8th 1794

2026-12-03 17:36 UTC. `{"status":"FOUND","state":"ok","verdict":"FOUND","scores":[969],"matched":["johnhawkinsdorchesterfebry8th1794"],"change":"UNCLEAR -> FOUND"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/hawkins.png", "f80b14c0d94385e9207ebcd64fd514b859fda7fd525c35e1d93c7943…` | ACCEPTED / SUCCESS | {"key": "7c891454065c872b4dc9b3d0108270b02f375347e551963bccc56de896806493", "state": "ok", "verdict": "FOUND", "status": "FOUND", "scores": [969], "change": "UNCLEAR -> FOUND"} | [0x99ee8067…](https://explorer-studio.genlayer.com/tx/0x99ee8067dda51e9b3e0a7b81b4ff43484fc7ae3b9c3fef88eb02860fd01e00e6) |

## Hawkins, whole page: not dated 1795

2026-12-03 17:47 UTC. `{"status":"ABSENT","state":"ok","verdict":"ABSENT","scores":[969],"matched":["johnhawkinsdorchesterfeby8th179"],"change":"UNCLEAR -> ABSENT"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/hawkins.png", "f80b14c0d94385e9207ebcd64fd514b859fda7fd525c35e1d93c7943…` | ACCEPTED / SUCCESS | {"key": "288bfcf7f90e4c4da25a2ae22bd4cb51d19789a4ca46db1a89adbe6bb643f84f", "state": "ok", "verdict": "UNCLEAR", "status": "UNCLEAR", "scores": [844], "change": "UNCLEAR"} | [0x5ae66ca4…](https://explorer-studio.genlayer.com/tx/0x5ae66ca49450f1815558b894317bf338a47d7233babdfe0a6fdc39a68361dde1) |
| scout | `check("https://pagescribe-scans.vercel.app/pages/hawkins.png", "f80b14c0d94385e9207ebcd64fd514b859fda7fd525c35e1d93c7943…` | ACCEPTED / SUCCESS | {"key": "288bfcf7f90e4c4da25a2ae22bd4cb51d19789a4ca46db1a89adbe6bb643f84f", "state": "ok", "verdict": "ABSENT", "status": "ABSENT", "scores": [969], "change": "UNCLEAR -> ABSENT"} | [0xd8c6379a…](https://explorer-studio.genlayer.com/tx/0xd8c6379ade2247d139cfbffdd13a7deeea69b10f250c0c2bee4f173b2733c28a) |

## Brocklesby, whole page: the two birds and two cats

2026-12-03 17:48 UTC. `{"status":"FOUND","state":"ok","verdict":"FOUND","scores":[1000],"matched":["igavethesetwobirdstotwocats"],"change":"UNCLEAR -> FOUND"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/brocklesby.png", "66d75e74cfc1f5a29efa5966fa4dd1acf03035f7d507f29ce7ece…` | ACCEPTED / SUCCESS | {"key": "ccadf75404dc804111c767f7200c51560221ffd150cd329fb51d3e2bcfb786e0", "state": "ok", "verdict": "FOUND", "status": "FOUND", "scores": [1000], "change": "UNCLEAR -> FOUND"} | [0x9b68a88b…](https://explorer-studio.genlayer.com/tx/0x9b68a88befe081b79a199a939656793fe71465cbae70d6be0fb33afaa5509a5f) |

## another file at the URL: Brocklesby's scan served for Dimsdale's hash changes nothing

2026-12-03 17:48 UTC. `{"status":"UNCLEAR","state":"different_file","verdict":"UNCLEAR","scores":[],"matched":[],"change":"UNCLEAR"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/brocklesby.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997…` | ACCEPTED / SUCCESS | {"key": "ab0032cce923bd03a906dd2f98899c2ca6b68d4538338e1894a48ae72bf7d3ad", "state": "different_file", "verdict": "UNCLEAR", "status": "UNCLEAR", "scores": [], "change": "UNCLEAR"} | [0x30a2aa07…](https://explorer-studio.genlayer.com/tx/0x30a2aa077e19d71f4da9163161bdd154617cf19c301cf087d0968becb9d1dc84) |

## escrow 0: 0.5 GEN for the payee once the line says £250

2026-12-03 17:49 UTC. `{"id":"0"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| payer | `create("0x2712Cc986D30864BF2416dC5708c673046A2B38E", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fef7af, "120,…` | ACCEPTED / SUCCESS | 0 | [0x6178a8e1…](https://explorer-studio.genlayer.com/tx/0x6178a8e145ff209eef751dc4902598389a38dec2daa74786ce34269ff1b9e4bf) |

## escrow 0: released (ScanQuote says it)

2026-12-03 17:49 UTC. released

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `release(0)` | ACCEPTED / SUCCESS | 500000000000000000 | [0x3825cc28…](https://explorer-studio.genlayer.com/tx/0x3825cc28e54d8dfade8d213a716bf44115be98ef6986fb5c541a95fbd2dd1077) |

## escrow 1: 0.3 GEN on the line saying £280, refundable after 10 minutes

2026-12-03 17:49 UTC. `{"id":"1"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| payer | `create("0x2712Cc986D30864BF2416dC5708c673046A2B38E", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fef7af, "120,…` | ACCEPTED / SUCCESS | 1 | [0xf819ef50…](https://explorer-studio.genlayer.com/tx/0xf819ef50daa5a7624cf79ef0fcfe09ad6226b58ac5938391a2ebc68488eabd6b) |

## escrow 1: release refused

2026-12-03 17:49 UTC. ScanQuote does not say the scan holds this quote: check it there first

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `release(1)` | ACCEPTED / ERROR | ScanQuote does not say the scan holds this quote: check it there first | [0x644c6882…](https://explorer-studio.genlayer.com/tx/0x644c6882c54ad80831216903a182d68c30c230068c4dee7601ba3d12dd3fb13e) |

## escrow 1: refund before the deadline refused

2026-12-03 17:49 UTC. the payee has until 2026-12-03T17:59:22 UTC

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| payer | `refund(1)` | ACCEPTED / ERROR | the payee has until 2026-12-03T17:59:22 UTC | [0x62f6a92a…](https://explorer-studio.genlayer.com/tx/0x62f6a92a4caf2089af710b49edc9d83aafb3f36f989102e83ec9307c841ab43b) |

## escrow 1: refunded after the deadline

2026-12-03 18:00 UTC. refunded

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| payer | `refund(1)` | ACCEPTED / SUCCESS | 300000000000000000 | [0xd8e90306…](https://explorer-studio.genlayer.com/tx/0xd8e9030604cecd027306a371f90c7798ababf9b114cda7492338e7cfb9e0d7d6) |

## withdrawals and books

2026-12-03 18:01 UTC. `{"totals":{"held":"0","owed":"0","paid_out":"800000000000000000"},"balance":"0","books":"OK","payee_received":"0.500"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| payee | `withdraw()` | ACCEPTED / SUCCESS | 500000000000000000 | [0xa2a2c468…](https://explorer-studio.genlayer.com/tx/0xa2a2c468be2467e56207f873c1e20b883447c3d5d1aa477e359262eb6f382857) |
| payer | `withdraw()` | ACCEPTED / SUCCESS | 300000000000000000 | [0xb9390651…](https://explorer-studio.genlayer.com/tx/0xb939065116c190a59a6e6c5587b1f1631291a0be0795b4ef089d7385cd1eca0f) |

## Dimsdale, the sum's line read again: still £250

2026-12-03 18:01 UTC. `{"status":"FOUND","state":"ok","verdict":"FOUND","scores":[965,965],"matched":["forthesumofl250payabletendays","forthesumofl250payabletendays"],"change":"FOUND"}`

| Who | Call | Status | Result | Transaction |
|---|---|---|---|---|
| scout | `check("https://pagescribe-scans.vercel.app/pages/dimsdale.png", "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fe…` | ACCEPTED / SUCCESS | {"key": "75e1d3b965c008133d0d675b9e776fc2fcc7c35081a0c345f03e11a831360424", "state": "ok", "verdict": "FOUND", "status": "FOUND", "scores": [965, 965], "change": "FOUND"} | [0x89d30ebf…](https://explorer-studio.genlayer.com/tx/0x89d30ebf023aa6cdf39fca1642e2f2bc138ad6feab189096ccc68dfd2dc87e7c) |

## Totals

`stats()` after the run: records 8, readings 10, FOUND 4, ABSENT 3, UNCLEAR 1, CONFLICT 0.
