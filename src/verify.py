import os, tempfile, boto3, pandas as pd
from common import load
s3 = boto3.client("s3"); b = os.environ["BUCKET"]
d = tempfile.mkdtemp()
for p in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix="velib_project/processed/hourly_by_zone/"):
    for o in p.get("Contents", []):
        if o["Key"].endswith(".parquet"):
            s3.download_file(b, o["Key"], f"{d}/{o['Key'].split('/')[-1]}")
sp = pd.read_parquet(d).rename(columns={"fill": "fill_spark", "n": "n_spark"})

raw, st = load()
df = raw.drop_duplicates(["station_id", "ts"]).merge(st, on="station_id")
df["bikes"] = df.mechanical.fillna(0) + df.ebike.fillna(0)
t = pd.to_datetime(df.ts, utc=True).dt.tz_convert("Europe/Paris")
df["hour"] = t.dt.hour; df["is_weekend"] = t.dt.dayofweek >= 5
df = df[df.capacity > 0]
df["fill"] = (df.bikes / df.capacity).clip(upper=1)
pdv = (df.groupby(["is_weekend", "hour", "zone"]).agg(fill_pandas=("fill", "mean"), n_pandas=("fill", "size")).reset_index())

m = sp.merge(pdv, on=["is_weekend", "hour", "zone"], how="outer", indicator=True)
print("groupes Spark :", len(sp), "| pandas :", len(pdv), "| absents d'un cote :", (m._merge != "both").sum())
b2 = m[m._merge == "both"]
print("ecart max sur le taux de remplissage :", round((b2.fill_spark - b2.fill_pandas).abs().max(), 4))
print("ecart max sur les effectifs :", (b2.n_spark - b2.n_pandas).abs().max())
