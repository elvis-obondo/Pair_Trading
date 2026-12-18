"""<COIN> (env COIN, default ANIME): merge the per-episode files into ONE episode file per dataset. Data only.

    COIN=<coin> python -I research/brainstorm/coin_merge_episodes.py <out_dir>

For each dataset (overall, weekly): {pfx}_episodes75_{name}.csv (price, trading, OI, oracle gap; one row per 7.5x / 6-hour episode)
  + {pfx}_episode_wallets_{name}.csv (wallet columns; the duplicate direction / move_% / size_after_% columns are dropped)
  + {pfx}_after_start_{name}.csv (size_after_%), joined on start_utc, one to one. Row counts and start times must match exactly.
Writes <out_dir>/{pfx}_episodes_{name}.csv. With DELETE_PARTS=1 the three input files are deleted after the merged file is written and read back.
"""
import os, sys
import pandas as pd

OUT = sys.argv[1]
COIN = os.environ.get("COIN", "ANIME"); PFX = COIN.lower()
for name in ("overall", "weekly"):
    parts = [os.path.join(OUT, f"{PFX}_{k}_{name}.csv") for k in ("episodes75", "episode_wallets", "after_start")]
    E, Wl, A = (pd.read_csv(p, parse_dates=["start_utc"]) for p in parts)
    assert len(E) == len(Wl) == len(A) and set(E.start_utc) == set(Wl.start_utc) == set(A.start_utc), name
    Wl = Wl.drop(columns=["direction", "move_%", "size_after_%"], errors="ignore")
    X = E.merge(Wl, on="start_utc", how="left", validate="one_to_one").merge(A[["start_utc", "size_after_%"]], on="start_utc", how="left", validate="one_to_one")
    fn = os.path.join(OUT, f"{PFX}_episodes_{name}.csv")
    X.to_csv(fn, index=False, float_format="%.6g")
    back = pd.read_csv(fn)
    assert back.shape == X.shape
    print(f"[MERGE] {COIN} {name}: {len(X)} episodes x {X.shape[1]} columns -> {fn}")
    if os.environ.get("DELETE_PARTS") == "1":
        for p in parts:
            os.remove(p)
        print(f"[MERGE]   deleted {', '.join(os.path.basename(p) for p in parts)}")
