import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import load
raw, st = load()
df = raw.merge(st, on="station_id")
df["bikes"] = df.mechanical.fillna(0) + df.ebike.fillna(0)
t = pd.to_datetime(df.ts, utc=True).dt.tz_convert("Europe/Paris")
df["hour"] = t.dt.hour
df = df[(df.capacity > 0) & (t.dt.dayofweek < 5)]
df["fill"] = (df.bikes / df.capacity).clip(upper=1)
g = df.groupby(["hour", "zone"]).fill.mean().unstack()
g.plot(marker="o", figsize=(8, 4))
plt.ylabel("taux de remplissage moyen"); plt.xlabel("heure (Paris), jours de semaine")
plt.title("Profil horaire par zone"); plt.grid(alpha=.3); plt.tight_layout()
plt.savefig("../results/hourly_profile.png", dpi=150)
print("ok")
