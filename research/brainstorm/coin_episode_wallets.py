"""<COIN> (env COIN, default ANIME; file names and outputs carry the coin; T0 = 00:00 of the first day of the coin flow file, dataset 1 warm-up = T0 + 7 days; dates below are the ANIME values): the wallets trading at market in each episode's start window and the 5 minutes before it. Data only, no ranking or tests.

    COIN=<coin> python -I research/brainstorm/coin_episode_wallets.py <data_dir> <out_dir>

Rules (user, 2026-12-11):
  Episodes = anime_episodes75_{overall,weekly}.csv (all, the ANIME 03-17 spike included).
  Slots = the wallet files' 5-minute bins (build5 full2 wallet_bin, ANIME rows, streamed to <data_dir>/wallet_ANIME_episode_days.parquet, plus
    wallet_ANIME_prev_days.parquet = the day before each 00:00 start whose day was not streamed, so the 23:55 "before" slot is present):
    "before" = the bin starting 5 minutes before the start window; "start" = the bin starting at the start window.
  A wallet is listed when it traded at market in the slot: taker_buy_usd + taker_sell_usd > 0. No wallet history.
  Per episode: wallets before, wallets at start, wallets in both, market buy and sell USD, top-3 share = the 3 largest wallets'
    (buy + sell) / all wallets' (buy + sell) in the slot; hole = any listed row in the slot carries the file's hole flag.
  size_after_% from anime_after_start_{name}.csv (blank where that file dropped the episode).
Writes <out_dir>/anime_episode_wallets_list.csv (one row per dataset, episode, slot, wallet) and anime_episode_wallets_{overall,weekly}.csv
(one row per episode).
"""
import os, sys
import numpy as np
import pandas as pd

D, OUT = sys.argv[1], sys.argv[2]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
W5 = pd.Timedelta(minutes=5)
w = pd.concat([pd.read_parquet(os.path.join(D, f)) for f in (f"wallet_{COIN}_episode_days.parquet", f"wallet_{COIN}_prev_days.parquet") if os.path.exists(os.path.join(D, f))])   # prev_days optional
w["bin"] = pd.to_datetime(w["bin"]).dt.tz_localize(None)
assert not w.duplicated(["wallet", "bin"]).any()
w["mkt_usd"] = w.taker_buy_usd + w.taker_sell_usd
print(f"[EPW] {COIN} wallet rows {len(w):,}; days {w.bin.dt.date.nunique()}; rows with market trading {(w.mkt_usd > 0).sum():,}")
w = w[w.mkt_usd > 0]
cols = ["wallet", "taker_buy_usd", "taker_sell_usd", "open_buy_usd", "open_sell_usd", "close_buy_usd", "close_sell_usd", "twap_usd", "n_taker_fills", "hole"]
g = {b: x for b, x in w.groupby("bin")}
empty = w.iloc[:0]


def top3(x):
    t = x.mkt_usd.sum()
    return x.mkt_usd.nlargest(3).sum() / t if t > 0 else np.nan


lists = []
for name in ("overall", "weekly"):
    E = pd.read_csv(os.path.join(OUT, f"{PFX}_episodes75_{name}.csv"), parse_dates=["start_utc"])
    A = pd.read_csv(os.path.join(OUT, f"{PFX}_after_start_{name}.csv"), parse_dates=["start_utc"])[["start_utc", "size_after_%"]]
    rows = []
    for _, e in E.iterrows():
        ts = e.start_utc
        sl = {"before": g.get(ts - W5, empty), "start": g.get(ts, empty)}
        for s, x in sl.items():
            y = x[cols].copy()
            y.insert(0, "slot", s); y.insert(0, "slot_utc", ts - W5 if s == "before" else ts); y.insert(0, "direction", e.direction)
            y.insert(0, "episode_start_utc", ts); y.insert(0, "dataset", name)
            lists.append(y.sort_values("taker_buy_usd", ascending=False))
        b, st = sl["before"], sl["start"]
        rows.append({"start_utc": ts, "direction": e.direction,
                     "wallets_before": b.wallet.nunique(), "wallets_start": st.wallet.nunique(), "wallets_in_both": len(set(b.wallet) & set(st.wallet)),
                     "buy_before_usd": b.taker_buy_usd.sum(), "sell_before_usd": b.taker_sell_usd.sum(),
                     "buy_start_usd": st.taker_buy_usd.sum(), "sell_start_usd": st.taker_sell_usd.sum(),
                     "top3_share_before": top3(b), "top3_share_start": top3(st),
                     "hole_before": bool(b.hole.any()), "hole_start": bool(st.hole.any()), "move_%": e["move_%"]})
    P = pd.DataFrame(rows).merge(A, on="start_utc", how="left")
    P.to_csv(os.path.join(OUT, f"{PFX}_episode_wallets_{name}.csv"), index=False, float_format="%.6g")
    print(f"\n[EPW] ===== dataset {name}: episodes {len(P)}; slots with a hole flag: before {int(P.hole_before.sum())}, start {int(P.hole_start.sum())}; "
          f"episodes with no market wallet at start {int((P.wallets_start == 0).sum())}")
    print("[EPW] wallets trading at market per slot (count of episodes by number of wallets):")
    bins = [-1, 0, 1, 2, 5, 10, 20, 50, 10**6]
    lab = ["0", "1", "2", "3-5", "6-10", "11-20", "21-50", "over 50"]
    t = pd.DataFrame({"before": pd.cut(P.wallets_before, bins, labels=lab).value_counts().reindex(lab),
                      "start": pd.cut(P.wallets_start, bins, labels=lab).value_counts().reindex(lab)})
    print(t.to_string())
    print(f"[EPW] middle wallets: before {P.wallets_before.median():.0f}, start {P.wallets_start.median():.0f}; "
          f"middle top-3 share at start {P.top3_share_start.median():.2f}")
L = pd.concat(lists)
L.to_csv(os.path.join(OUT, f"{PFX}_episode_wallets_list.csv"), index=False, float_format="%.6g")
print(f"\n[EPW] wrote {PFX}_episode_wallets_list.csv ({len(L):,} rows) and {PFX}_episode_wallets_{{overall,weekly}}.csv in {OUT}")
