# Yelp Big Data Analysis

Distributed processing of Yelp reviews using Hadoop HDFS, MapReduce Streaming and Apache Spark.

## Project objectives
- Ingest and clean Yelp review data.
- Store datasets in HDFS and Parquet format.
- Implement equivalent analytics with Hadoop MapReduce and Apache Spark.
- Compare execution times across dataset sizes and Spark parallelism settings.
- Prepare cleaned data for downstream AI/ML tasks.

## Architecture
- **Storage:** HDFS on a Dockerized Hadoop 3.4.3 cluster.
- **Processing:** Hadoop MapReduce Streaming and Apache Spark 3.5.9.
- **Data format:** JSON for raw reviews; Parquet for cleaned data and Spark processing.
- **Language:** Python.
- **Experiments:** 10k, 50k and 100k review datasets; three measured runs per configuration.

## Repository structure
```text
config/hadoop/       Hadoop client configuration
dataset/             Local datasets (not tracked by Git)
docs/                Project documentation
experiments/         Benchmark and validation scripts
mapreduce/           Hadoop Streaming mapper/reducer jobs
reports/figures/     Generated benchmark charts
scripts/             Dataset and graph generation scripts
spark/               Spark ingestion and analytics jobs
```

## Analytics jobs
### 1. Word Count
Counts occurrences of words in review text. Text is converted to lowercase and tokenized using alphabetic characters (`[a-z]+`). Implemented with Hadoop Streaming and Spark.

### 2. Average Rating per Business
Computes the number of reviews and average star rating for each business. Both implementations use the same input records and round average ratings to six decimal places.

## Dataset
The project uses the Yelp Open Dataset. The original dataset is not included in this repository. A 100,000-review sample and benchmark subsets of 10,000, 50,000 and 100,000 reviews were prepared locally.

The ingestion pipeline filters records with missing identifiers, invalid star values (outside 1–5), or empty review text. The validated 100k sample contained 100,000 accepted records and zero rejected records.

## Environment
The Hadoop cluster is run separately using Docker Compose. The current development setup uses Hadoop 3.4.3 with a NameNode, two DataNodes, a ResourceManager and a NodeManager. Spark jobs use Apache Spark 3.5.9 with Python 3.10 and Java 11.

The Hadoop Compose project and cluster are external to this repository. Configure the cluster and ensure the containers are running before executing jobs. The Spark container must be connected to the Hadoop Docker network and mounted with this repository and `config/hadoop`.

## Running the jobs
Run commands from the project root. The Hadoop cluster must be running and the required input data must already be available in HDFS.

### Spark ingestion
```powershell
docker run --rm --network tp-hadoop_default -v "D:\BigDataProject:/project" -v "D:\BigDataProject\config\hadoop:/opt/spark/conf" -e HADOOP_CONF_DIR=/opt/spark/conf apache/spark:3.5.9-python3 python3 /project/spark/ingestion.py
```

### Spark Word Count
```powershell
docker run --rm --network tp-hadoop_default -v "D:\BigDataProject:/project" -v "D:\BigDataProject\config\hadoop:/opt/spark/conf" -e HADOOP_CONF_DIR=/opt/spark/conf apache/spark:3.5.9-python3 python3 /project/spark/wordcount.py
```

### Spark Average Rating
```powershell
docker run --rm --network tp-hadoop_default -v "D:\BigDataProject:/project" -v "D:\BigDataProject\config\hadoop:/opt/spark/conf" -e HADOOP_CONF_DIR=/opt/spark/conf apache/spark:3.5.9-python3 python3 /project/spark/average_rating.py
```

MapReduce jobs are submitted through Hadoop Streaming using the mapper and reducer scripts in `mapreduce/`. See `docs/experimental_results.md` for benchmark methodology and results.

## Validation
- Word Count: 65,818 unique words in both implementations; zero mismatches.
- Average Rating on 100k reviews: 9,973 businesses in both implementations; zero mismatches.
- Average Rating benchmark outputs: zero mismatches for 10k, 50k and 100k datasets.

## Benchmark results
The experimental results and charts are documented in [`docs/experimental_results.md`](docs/experimental_results.md). Charts are stored in `reports/figures/`.

## AI/ML handoff
The cleaned 100k-review Parquet dataset is available in HDFS at `/data/clean/reviews_100k`. It can be used as input for downstream machine-learning experiments.

## Notes
- Dataset files and generated intermediate exports are intentionally excluded from Git.
- Yelp Open Dataset usage is subject to the dataset terms and license.
- Benchmark timings depend on the local machine, Docker resources and cluster state.
