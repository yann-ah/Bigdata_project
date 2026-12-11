import os, time, boto3
s3 = boto3.client("s3"); b = os.environ["BUCKET"]
def size(prefix):
    n = t = 0
    for p in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix=prefix):
        for o in p.get("Contents", []): n += 1; t += o["Size"]
    return n, t
for name, pre in [("CSV bruts (releves)", "velib_project/raw/date="), ("Parquet clean", "velib_project/processed/clean/")]:
    n, t = size(pre); print(f"{name} : {n} fichiers, {t/1e3:.1f} Ko")
t0 = time.time()
from common import load
raw, st = load()
print("pandas : lecture S3 des CSV :", round(time.time() - t0, 1), "s,", len(raw), "lignes")
