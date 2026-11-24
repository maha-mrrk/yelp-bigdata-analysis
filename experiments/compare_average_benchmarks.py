from pyspark.sql import SparkSession
from pyspark.sql.functions import col, abs as sql_abs

spark = SparkSession.builder.appName('CompareAverageBenchmarks').getOrCreate()
spark.sparkContext.setLogLevel('ERROR')

for volume in ['10k', '50k', '100k']:
    mr_path = f'hdfs://namenode:9000/tmp/mr_average_{volume}_run1'
    sp_path = f'hdfs://namenode:9000/data/benchmarks/spark_average_{volume}_run1'
    mr = spark.read.option('sep', '\t').option('inferSchema', 'true').csv(mr_path).toDF('business_id', 'mr_count', 'mr_avg')
    sp = spark.read.option('sep', '\t').option('inferSchema', 'true').csv(sp_path).toDF('business_id', 'sp_count', 'sp_avg')
    joined = mr.join(sp, 'business_id', 'full_outer')
    mismatches = joined.filter(col('mr_count').isNull() | col('sp_count').isNull() | (col('mr_count') != col('sp_count')) | (sql_abs(col('mr_avg') - col('sp_avg')) > 0.000001))
    print(f'\n=== {volume} ===')
    print(f'MapReduce businesses: {mr.count()}')
    print(f'Spark businesses: {sp.count()}')
    n = mismatches.count()
    print(f'Mismatches: {n}')
    print('SUCCESS' if n == 0 else 'MISMATCH DETECTED')

spark.stop()
