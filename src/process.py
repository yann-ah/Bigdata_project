import os, time, boto3
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType, StructField, StringType, IntegerType

t0 = time.time()
sess = boto3.Session(); cr = sess.get_credentials().get_frozen_credentials()
ep = sess.client("s3").meta.endpoint_url
B = os.environ["BUCKET"]; base = f"s3a://{B}/velib_project"

spark = (SparkSession.builder.master("local[*]").appName("velib").config("spark.executor.instances","1").config("spark.executor.cores","1").config("spark.executor.memory","512m").config("spark.executor.memoryOverhead","256m").config("spark.kubernetes.executor.request.cores","0.25").config("spark.kubernetes.executor.limit.cores","0.5")
  .config("spark.hadoop.fs.s3a.endpoint", ep)
  .config("spark.hadoop.fs.s3a.path.style.access", "true")
  .config("spark.hadoop.fs.s3a.aws.credentials.provider", "org.apache.hadoop.fs.s3a.TemporaryAWSCredentialsProvider")
  .config("spark.hadoop.fs.s3a.access.key", cr.access_key)
  .config("spark.hadoop.fs.s3a.secret.key", cr.secret_key)
  .config("spark.hadoop.fs.s3a.session.token", cr.token)
  .getOrCreate())

# Schéma explicite des relevés : on type tout dès la lecture
RAW_SCHEMA = StructType([
  StructField("station_id", StringType(), True),
  StructField("ts", StringType(), True),
  StructField("mechanical", IntegerType(), True),
  StructField("ebike", IntegerType(), True),
  StructField("docks", IntegerType(), True),
])

# Stations : station_id en chaîne pour éviter les soucis de jointure
st = (spark.read.option("multiLine", True).json(f"{base}/raw/stations_info.json")
      .select(F.col("station_id").cast("string"), "name", "capacity", "zone", "center"))

raw = (spark.read.option("header", True).schema(RAW_SCHEMA)
       .csv(f"{base}/raw/date=*/status_*.csv")
       .withColumn("ts", F.to_timestamp("ts")))

print("schéma relevés:"); raw.printSchema()
print("lignes brutes:", raw.count())
print("stations:", st.count())
print("duree lecture (s):", round(time.time() - t0, 1))
