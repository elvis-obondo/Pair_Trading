"""HL-TARGET2 step C: actual spot cost of one instance, read from AWS (read-only describe calls). Spot is billed per second at the spot price in force.
    python s2c_spot_cost.py INSTANCE_ID END_UTC   (region ap-northeast-1; END_UTC = first time the watcher saw "terminated", e.g. 2026-11-21T23:59:09Z, so the cost is an upper bound by under a minute of polling plus the shutdown)
Prints: instance type, AZ, launch time, the end time given, the price steps over the run, and cost = sum(price x seconds at that price). EBS and data transfer are not included."""
import json
import subprocess
import sys
from datetime import datetime, timezone

REGION = "ap-northeast-1"


def aws(*a):
    return json.loads(subprocess.check_output(["aws", *a, "--region", REGION, "--output", "json"]))


def ts(x):
    return datetime.fromisoformat(x.replace("Z", "+00:00")).astimezone(timezone.utc)


iid = sys.argv[1]
r = aws("ec2", "describe-instances", "--instance-ids", iid)["Reservations"][0]["Instances"][0]
itype, az, launch = r["InstanceType"], r["Placement"]["AvailabilityZone"], ts(r["LaunchTime"])
end = ts(sys.argv[2])
reason = "end time given on the command line (the watcher's first sighting of terminated); AWS no longer returns the stop time"
print(f"[S2C-COST] {iid} {itype} {az}; launch {launch:%Y-%m-%dT%H:%M:%SZ}; end {end:%Y-%m-%dT%H:%M:%SZ} ({reason}); seconds {int((end - launch).total_seconds())}")
h = aws("ec2", "describe-spot-price-history", "--instance-types", itype, "--availability-zone", az, "--product-descriptions", "Linux/UNIX",
        "--start-time", launch.strftime("%Y-%m-%dT%H:%M:%SZ"), "--end-time", end.strftime("%Y-%m-%dT%H:%M:%SZ"))["SpotPriceHistory"]
pts = sorted((ts(x["Timestamp"]), float(x["SpotPrice"])) for x in h)
older = aws("ec2", "describe-spot-price-history", "--instance-types", itype, "--availability-zone", az, "--product-descriptions", "Linux/UNIX",
            "--end-time", launch.strftime("%Y-%m-%dT%H:%M:%SZ"), "--max-items", "1")["SpotPriceHistory"]
assert older, "no price point at or before launch"
steps = [(launch, float(older[0]["SpotPrice"]))] + [(t, p) for t, p in pts if t > launch]
cost = 0.0
for i, (t, p) in enumerate(steps):
    t2 = steps[i + 1][0] if i + 1 < len(steps) else end
    sec = (min(t2, end) - t).total_seconds()
    cost += p * sec / 3600
    print(f"[S2C-COST]   from {t:%m-%d %H:%M:%S}Z price ${p:.4f}/h for {sec:.0f} s")
print(f"[S2C-COST] total spot cost ${cost:.2f} (instance only; EBS and data transfer not included); the cap was $3.00/h x {(end - launch).total_seconds() / 3600:.2f} h = ${3.0 * (end - launch).total_seconds() / 3600:.2f}")
