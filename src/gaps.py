import boto3, os, datetime as dt
s3 = boto3.client("s3")
ts = []
for p in s3.get_paginator("list_objects_v2").paginate(Bucket=os.environ["BUCKET"], Prefix="velib_project/raw/date="):
    for o in p.get("Contents", []):
        d, f = o["Key"].split("/")[-2:]
        ts.append(dt.datetime.strptime(d[5:] + f[7:11], "%Y-%m-%d%H%M"))
ts.sort()
print("releves :", len(ts), "| du", ts[0], "au", ts[-1], "(UTC)")
attendus = int((ts[-1] - ts[0]).total_seconds() // 900) + 1
print("attendus (1/15 min) :", attendus, "| obtenus :", len(ts), "| taux :", round(100 * len(ts) / attendus, 1), "%")
print("\ntrous > 30 min :")
for a, b in zip(ts, ts[1:]):
    if (b - a) > dt.timedelta(minutes=30):
        print(" ", a, "->", b, "| duree", b - a, "| ~", int((b - a).total_seconds() // 900) - 1, "releves perdus")
