import pandas as pd
from common import load
raw, st = load()
df = raw.drop_duplicates(["station_id", "ts"]).merge(st, on="station_id")
df["bikes"] = df.mechanical.fillna(0) + df.ebike.fillna(0)
t = pd.to_datetime(df.ts, utc=True).dt.tz_convert("Europe/Paris")
df["hour"] = t.dt.hour
df = df[(t.dt.dayofweek < 5) & (df.capacity > 0)]
df["vide"] = df.bikes <= 1
df["pleine"] = df.docks == 0

def per(mask, name):
    g = df[mask].groupby(["zone", "center"]).agg(vide=("vide", "mean"), pleine=("pleine", "mean"))
    g.columns = [f"{c}_{name}" for c in g.columns]
    return g

out = per(df.hour.between(7, 9), "matin").join(per(df.hour.between(17, 20), "soir"))
out["tension"] = out.sum(axis=1)
print("== Tension par secteur (part du temps vide <=1 velo / pleine), jours de semaine ==")
print(out.sort_values("tension", ascending=False).round(2).to_string())

print("\n== Part de velos electriques par zone et heure cle ==")
e = df[df.hour.isin([6, 9, 12, 18, 21])].groupby(["zone", "hour"]).apply(lambda g: g.ebike.sum() / max(g.bikes.sum(), 1))
print(e.unstack("hour").round(2).to_string())

print("\n== Velos moyens par station (renfort / rééquilibrage) ==")
m = df[df.hour.isin([6, 11, 20])].groupby(["zone", "hour"]).bikes.mean().unstack("hour")
m["delta_6h_11h"] = m[11] - m[6]
print(m.round(1).to_string())
