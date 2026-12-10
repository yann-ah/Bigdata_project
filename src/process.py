import os, time, boto3
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

t0 = time.time()
sess = boto3.Session(); cr = sess.get_credentials().get_frozen_credentials()
ep = sess.client("s3").meta.endpoint_url
B = os.environ["BUCKET"]; base = f"s3a://{B}/velib_project"

spark = (SparkSession.builder.master("local[*]").appName("velib")
  .config("spark.hadoop.fs.s3a.endpoint", ep)
  .config("spark.hadoop.fs.s3a.path.style.access", "true")
  .config("spark.hadoop.fs.s3a.aws.credentials.provider", "org.apache.hadoop.fs.s3a.TemporaryAWSCredentialsProvider")
  .config("spark.hadoop.fs.s3a.access.key", cr.access_key)
  .config("spark.hadoop.fs.s3a.secret.key", cr.secret_key)
  .config("spark.hadoop.fs.s3a.session.token", cr.token)
  .getOrCreate())

RAW_SCHEMA = StructType([
  StructField("station_id", StringType(), True),
  StructField("ts", StringType(), True),
  StructField("mechanical", IntegerType(), True),
  StructField("ebike", IntegerType(), True),
  StructField("docks", IntegerType(), True),
])

st = (spark.read.option("multiLine", True).json(f"{base}/raw/stations_info.json")
      .select(F.col("station_id").cast("string"), "name", "capacity", "zone", "center"))

raw = (spark.read.option("header", True).schema(RAW_SCHEMA)
       .csv(f"{base}/raw/date=*/status_*.csv")
       .withColumn("ts", F.to_timestamp("ts")))

# Heure de Paris, heure de la journée, week-end (1 = dimanche, 7 = samedi)
df = (raw.join(st, "station_id")
  .withColumn("tp", F.from_utc_timestamp("ts", "Europe/Paris"))
  .withColumn("hour", F.hour("tp"))
  .withColumn("is_weekend", F.dayofweek("tp").isin(1, 7)))

print("lignes brutes:", raw.count())
print("lignes apres jointure:", df.count())
print("stations avec relevés:", df.select("station_id").distinct().count())
df.select("station_id", "ts", "tp", "hour", "is_weekend").show(3, False)
print("duree (s):", round(time.time() - t0, 1))