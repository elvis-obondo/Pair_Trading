# LIVE1: a live burst alarm from the SEC1 model (design note, user 2026-12-25: "write the live feed design note")

Nothing is built or launched by this note. Every step below needs its own checker review, and every spend needs the user's yes with a cost.

## 0. What it is for

The SEC1 model tells us, second by second, that a Hyperliquid burst is likely within 30 s on one of 26 coins.
On four unseen months it caught about 16 in 100 calls at 20 calls a day (hit share 0.1578), about 23 s ahead (NUMBERS [SEC1-EVAL]).
The caught bursts moved a median of 42.7 bp within a minute (NUMBERS [SEC1-SIZE]).
It does not say which way a burst goes, or how big it will be (NUMBERS [SEC1-EVAL] MOVE LEFT, [SEC1-CONF]).

LIVE1 is therefore an **alarm, not a trader**. Its gate failed on money, so nothing here places orders.

## 1. What the model reads (259 inputs, every second, per coin)

The inputs are those in sec1_features.py. Live, each comes from a source below. Counts are by the feature list in that file's docstring.

| Group | Inputs | Live source | Status |
|---|---|---|---|
| HL price, volume, trade count, buy share, trade size, time since last trade, trailing move and activity, trigger times (7 windows) | 62 | HL public trades websocket (coin, side, px, sz, time, tid, users). Training used the node-fills archive instead (spike3/ticks/day), on-book fills only (dir in ONBOOK), ordered by (time, seq), buy share from the fill side. That grid also drives the HL norms, the IN-BURST skip and the burst rule | LIVE **if** the ws trades match the archive on-book fills: same trades, same side, same order (to check). The buy share depends on `side` too |
| Binance, the same 62 | 62 | Binance USD-M futures aggTrade stream (training used USD-M futures aggTrades; kBONK / kFLOKI = 1000BONKUSDT / 1000FLOKIUSDT) | LIVE |
| OKX, the same 62 (CAKE blank, as in training) | 62 | OKX public trades for the SWAP contracts (training used OKX SWAP trade archives) | LIVE, channel to confirm |
| HL distinct taker wallets per second (7 windows) | 7 | HL trades `users` plus `side` | LIVE if `side` is the taker side (not yet checked on a live sample) |
| HL forced-liquidation share, backstop + ADL share, closing share, TWAP share (4 x 7 windows) | 28 | **Not in any public feed.** Only a self-run Hyperliquid node writes fills with these fields | NODE ONLY |
| Price gaps HL vs Binance and OKX, and their changes | 16 | the three trade feeds | LIVE |
| Market: coins with a recent trigger, mean move across coins | 4 | the three trade feeds, all 26 coins | LIVE |
| Context: hour, weekday, time since the coin's last burst, the coin's normal levels | 5 | computed | LIVE |
| Order book, one snapshot a minute: spread, imbalance, depth, slippage for $1k | 13 | HL l2Book websocket | LIVE, depth levels to check |

Sources for the LIVE and NODE labels: research/model/diagnostics/live_source_check.py (Hyperliquid docs read on 2026-12-10), facts F1, F2, F5 and F6.
- Public trades carry no liquidation flag, no open/close direction and no TWAP flag.
- Fills with those fields come only per user address, or from a self-run non-validator node.

## 2. The history it needs before it can start

Every input is scaled to the coin's own normal level over the previous 7 days. The normal levels are rebuilt each hour from windows that end before the hour.
- **7 days of trades** per venue: the normal levels, plus trigger and burst times.
- **7 days of minute book snapshots**: the book columns are scaled to their 7-day medians.
- The longest window is 1 h and the CALM tag looks back 6 h, so 7 days covers everything.

There are two ways to get the 7 days:
- (a) Record live for 7 days before the first alarm. This is simplest, and it uses the same feed the alarm will use.
- (b) Backfill from the archives, then join to the live feed. HL's node archive is requester-pays, and the HL and Binance archives are a day behind. Ruled out as the main path. It is too fiddly, and the join is itself a source of mismatch.

**Recommendation: (a).**

## 3. The live loop (each second)

1. Take the trades stamped up to the end of second s from the three feeds, plus the latest book minute that has ended.
2. Update the per-second grids and the windows, and compute the 259 inputs exactly as sec1_features.py does.
3. Skip the coin while it is IN-BURST, as in training: those rows were never trained or scored.
4. Score with the main model. Call when the score >= T, at most one call per coin per 60 s, as in sec1_eval.py.
5. Send the alarm: coin, time, score. The direction model's pick may be shown, but it must be marked a coin flip.

The warning is about 23 s at the median, so a second or two of delay is fine. The real bound is computing 259 inputs for 26 coins inside each second.

## 4. Matching training exactly (the main risk)

A live input that differs from its training version quietly breaks the model. Planned checks:
- **Code reuse.** The live inputs use the same functions as sec1_features.py where possible, not a rewrite.
- **Replay check.** Record 1 day live, rebuild the same day from the archives with the training code, and compare all 259 inputs and the score, second by second. The pass rule (max relative difference) would be fixed in the brief.
- **Known differences to settle first:**
  - **HL ws trades vs the archive on-book fills**: the same trades (no backstop or ADL prints, none missing), one row per trade or per fill, the same side, the same order. If they differ, every HL input, the 7-day norms and the IN-BURST skip shift quietly. The replay check is the test for it.
  - The trades `side` meaning (taker or not), from one live sample. Both the HL buy share and HL_tkr depend on it.
  - since_burst (and the trig and since inputs) are capped at 86,400 s, so they need at most 1 day of history, but in training they are blank only before a coin's first burst or trade. In a fresh recording they start blank and are right after day 1; the replay check compares them only after that.
  - The l2Book level count against the archive book used in training (F2: REST l2Book gives at most 20 levels per side).
  - REC-TEST saw one l2Book message every ~18 s per coin on the websocket (logs/rec_test/rec_test.log, median gap 18.331 s). That is enough for a minute snapshot, but it is the rate to plan for.
  - OKX contract size, which cancels as in training.

## 5. The node question (the big cost)

The 28 node-only inputs need a self-run Hyperliquid non-validator node.
- The node README asks for 16 vCPU, 128 GB RAM and a 500 GB SSD, runs in Tokyo, and writes about 100 GB of logs a day (F6).
- On AWS that is an r7i.4xlarge-class machine running all month. The rate here is a guess from the r7i.2xlarge's ~$0.66/h, not a quote: about **$950-1,000 a month** with disk.

The cheaper route is to **drop the 28 inputs and retrain**:
- The test is one walk-forward run without them, then the same eval. The last walk took 2.69 h at ~$2.65/h, about $7.12 (NUMBERS [SEC1-WALK]). The eval cost about $0.11 (NUMBERS [SEC1-EVAL]). **Total about $7-8**, worst case about $25 at the hard stops.
- If the score holds near 0.2717 at 20 a day, no node is needed.
- The test reuses the settings tuned with the 28 inputs (sec1_tune_best.json). If the score drops, a re-tune without them is the user's call.

**Recommendation: run this test first. It decides the whole cost of LIVE1.**

## 6. Which model runs live

- The data ends 2026-10-14. It is now 2026-12-25, so the newest model has not seen the last ten weeks.
- Option 1: use the October fold's model as it is (trained to September). It costs nothing, but it is the stalest.
- Option 2: pull 2026-10-15 to now for all three venues and retrain.
  - This also gives a clean test on months nobody has looked at.
  - The cost is a pull plus a walk run, sized in its own brief.
- **Recommendation: option 2,** combined with the section 5 test if possible, so one retrain answers both.

## 7. Running cost once live (estimates, to be priced in the build brief)

| Part | Machine | Rough cost |
|---|---|---|
| Feed recorder + input builder + scorer | one small always-on server (r7i.large class, ~$0.165/h as in aws_sec1z_launch_cmd.txt) | ~$120 a month |
| Storage of the recorded feed | S3 | REC-TEST: HL feed about 0.14 GB/day lz4 for 26 coins; Binance + OKX to be measured |
| Node (only if section 5 fails) | r7i.4xlarge class + 500 GB disk | ~$950-1,000 a month |

## 8. Order of work (each a separate yes)

1. **No-node test** (section 5), possibly with the data refresh (section 6). It decides the cost.
2. **Live sample** (about 1 h, a few cents): confirm the HL ws trades against the archive on-book fills for the same hour (same trades, side, order; the archive arrives later), the trades `side`, the l2Book levels, and the OKX channel and its fields.
3. **Recorder**, all three venues, run for 7 days (the warm-up), on the small server.
4. **Live input builder + replay check** on a recorded day (section 4).
5. **Alarm on**: scorer, threshold, lockout and delivery.

## 9. Open questions for the user

- Where should alarms go (screen, phone message, a log only)?
- How many alarms a day: 5, 20 or 50, i.e. which threshold?
- Is a monthly bill of about $120 acceptable? A node would push it to about $1,000.
