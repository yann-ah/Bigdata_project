#!/bin/bash
# Diagnostic de la collecte Velib : S3, CronJob, pods, expiration des cles
source .env 2>/dev/null
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
export AWS_PROFILE=default
echo "== date UTC : $(date -u) =="
echo "== 1. cles S3 + releves par jour =="
python - << 'PY'
import boto3, os, collections, configparser, base64, json, datetime
s3 = boto3.client("s3"); c = collections.Counter(); last = None
try:
    for p in s3.get_paginator("list_objects_v2").paginate(Bucket=os.environ["BUCKET"], Prefix="velib_project/raw/date="):
        for o in p.get("Contents", []):
            c[o["Key"].split("/")[2]] += 1
            if last is None or o["LastModified"] > last[1]: last = (o["Key"].split("raw/")[1], o["LastModified"])
    for d, n in sorted(c.items()): print(d, n, "releves")
    print("total :", sum(c.values()), "| dernier :", last)
except Exception as e:
    print("ERREUR S3 :", e)
try:
    cp = configparser.ConfigParser(); cp.read(os.path.expanduser("~/.aws/credentials"))
    t = cp["default"]["aws_session_token"].split(".")[1]; t += "=" * (-len(t) % 4)
    d = json.loads(base64.urlsafe_b64decode(t))
    f = lambda x: datetime.datetime.fromtimestamp(x, datetime.timezone.utc)
    print("cles du .env : emises", f(d["iat"]), "| expirent", f(d["exp"]))
except Exception as e:
    print("expiration illisible :", e)
PY
echo "== 2. cronjob =="
kubectl get cronjob velib-collect
echo "== 3. pods / quota =="
kubectl get pods
kubectl describe resourcequota onyxia-quota | grep pods
echo "== 4. logs du dernier pod velib-collect =="
P=$(kubectl get pods -o name | grep velib-collect | tail -1)
echo "$P"; [ -n "$P" ] && kubectl logs "$P" | tail -4
echo "== 5. git =="
git status --short; git log --format='%h %an %ad %s' --date=short | head -12
