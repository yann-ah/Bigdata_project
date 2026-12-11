import os, time
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

t0 = time.time()
import configparser, re
_h = os.path.expanduser("~/.aws")
_c = configparser.ConfigParser(); _c.read(f"{_h}/credentials"); _k = _c["default"]
class cr: access_key = _k["aws_access_key_id"]; secret_key = _k["aws_secret_access_key"]; token = _k["aws_session_token"]
ep = re.search(r"endpoint_url\s*=\s*(\S+)", open(f"{_h}/config").read()).group(1)
B = os.environ["BUCKET"]; base = f"s3a://{B}/velib_project"

spark = (SparkSession.builder.master("local[1]").appName("velib")
  .config("spark.driver.memory", "768m")
  .config("spark.sql.session.timeZone", "UTC").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "4")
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
      .select(F.col("station_id").cast("string"), "name", F.col("capacity").cast("int"), "zone", "center"))

raw = (spark.read.option("header", True).schema(RAW_SCHEMA)
       .csv(f"{base}/raw/date=*/status_*.csv")
       .withColumn("ts", F.to_timestamp("ts")))

# --- Qualité : comptages pour le rapport ---
n_raw = raw.count()
n_vide = raw.filter(F.col("mechanical").isNull() | F.col("ebike").isNull()).count()
dedup = raw.dropDuplicates(["station_id", "ts"])
n_dup = n_raw - dedup.count()

# --- Heure de Paris, week-end (1 = dimanche, 7 = samedi), jointure, taux de remplissage ---
df = (dedup.join(st, "station_id")
  .withColumn("tp", F.from_utc_timestamp("ts", "Europe/Paris"))
  .withColumn("hour", F.hour("tp"))
  .withColumn("is_weekend", F.dayofweek("tp").isin(1, 7))
  .withColumn("bikes", F.coalesce("mechanical", F.lit(0)) + F.coalesce("ebike", F.lit(0)))
  .filter(F.col("capacity") > 0)
  .withColumn("fill", F.least(F.col("bikes") / F.col("capacity"), F.lit(1.0))))

print("lignes brutes:", n_raw, "| lignes avec valeur vide:", n_vide, "| doublons:", n_dup)
print("lignes apres jointure:", df.count(), "| stations avec relevés:", df.select("station_id").distinct().count())
print("bikes+docks > capacity:", df.filter(F.col("bikes") + F.col("docks") > F.col("capacity")).count())
print("bikes+docks < capacity:", df.filter(F.col("bikes") + F.col("docks") < F.col("capacity")).count())
df.select("station_id", "ts", "tp", "hour", "is_weekend").show(3, False)

# --- Agrégats ---
hourly = (df.groupBy("is_weekend", "hour", "zone")
          .agg(F.avg("fill").alias("fill"), F.count("*").alias("n")))
top = (df.withColumn("vide", (F.col("bikes") <= 1).cast("int"))
         .withColumn("pleine", (F.col("docks") == 0).cast("int"))
         .groupBy("name", "zone")
         .agg(F.round(F.avg("vide"), 3).alias("p_vide"), F.round(F.avg("pleine"), 3).alias("p_pleine"))
         .orderBy(F.desc("p_vide")))

# --- Sorties Parquet ---
df.write.mode("overwrite").parquet(f"{base}/processed/clean")
hourly.write.mode("overwrite").parquet(f"{base}/processed/hourly_by_zone")
top.write.mode("overwrite").parquet(f"{base}/processed/station_tension")

hourly.orderBy("is_weekend", "hour", "zone").show(60)
top.show(10, False)
print("duree Spark (s):", round(time.time() - t0, 1))
