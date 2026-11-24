# Experimental Results and Performance Evaluation

## 1. Experimental setup
The project evaluates Hadoop MapReduce Streaming and Apache Spark on Yelp review data. Three dataset sizes were used: 10,000, 50,000 and 100,000 reviews. Each configuration has three measured runs. Reported values are medians, which reduce the influence of unusually short or long individual runs.

The benchmark CSV used as the source of truth is `experiments/results.csv`. The historical `results_backup.csv` is not used in the calculations in this report.

## 2. Experiment definitions
| Experiment | Description |
|---|---|
| E1 | Spark execution time as dataset size increases, using `local[2]`. |
| E2 | Spark parallelism comparison on 100k reviews: `local[1]`, `local[2]`, `local[4]`. |
| E3 | Word Count: Hadoop MapReduce versus Spark at three dataset sizes. |
| E4 | Hadoop MapReduce Average Rating at three dataset sizes. |
| E5 | Spark Average Rating at three dataset sizes. |

## 3. Results
### E1 — Spark scaling
| Dataset | Median time (s) |
|---:|---:|
| 10k | 15.535 |
| 50k | 18.462 |
| 100k | 21.424 |

![E1 Spark scaling](../reports/figures/E1_spark_scaling.png)

### E2 — Spark parallelism
| Configuration | Median time (s) |
|---|---:|
| local[1] | 22.096 |
| local[2] | 21.424 |
| local[4] | 21.432 |

![E2 Spark parallelism](../reports/figures/E2_spark_parallelism.png)

### E3 — Word Count comparison
| Dataset | MapReduce (s) | Spark (s) |
|---:|---:|---:|
| 10k | 34.995 | 27.715 |
| 50k | 47.300 | 30.009 |
| 100k | 73.044 | 32.867 |

![E3 Word Count comparison](../reports/figures/E3_wordcount_comparison.png)

**Methodological limitation:** the MapReduce measurement includes job execution and writing its output to HDFS. The Spark Word Count benchmark measures Docker/Spark startup and computation but does not write the result to HDFS. Therefore, E3 is an indicative comparison, not a fully equivalent end-to-end benchmark.

### E4/E5 — Average Rating comparison
| Dataset | MapReduce (s) | Spark (s) |
|---:|---:|---:|
| 10k | 33.954 | 26.655 |
| 50k | 35.790 | 29.017 |
| 100k | 37.273 | 27.116 |

![E4/E5 Average Rating comparison](../reports/figures/E4_E5_average_rating_comparison.png)

Both timings include the corresponding job execution and output writing. The Spark benchmark includes Docker/Spark startup and writes the TSV result to HDFS.

## 4. Functional validation
### Word Count
The two implementations produced 65,818 unique words on the 100k dataset. A full comparison found zero mismatches.

### Average Rating
On the 100k dataset, both implementations produced results for 9,973 businesses, with zero mismatches. Benchmark outputs were also compared for all three dataset sizes:
| Dataset | MapReduce businesses | Spark businesses | Mismatches |
|---:|---:|---:|---:|
| 10k | 3,930 | 3,930 | 0 |
| 50k | 8,026 | 8,026 | 0 |
| 100k | 9,973 | 9,973 | 0 |

## 5. Interpretation
- Spark execution time increases as the input grows from 10k to 100k reviews in E1.
- In E2, `local[1]`, `local[2]` and `local[4]` have similar median times on this workload and environment; increasing the number of local worker threads did not produce a substantial improvement.
- In E3, Spark has lower measured times, but the output-writing difference prevents a strict apples-to-apples conclusion.
- In E4/E5, Spark has lower measured end-to-end times for all three tested volumes.
- Functional parity checks are important: the measured implementations produced matching analytical results.

## 6. Limitations and reproducibility
- Results are specific to the local machine, Docker resource allocation, cluster state and software versions.
- Only three measured runs were performed per configuration.
- The E3 Word Count benchmark has a difference in output-writing scope, as described above.
- E1/E2 Spark measurements are execution-time measurements and should not be compared directly with the end-to-end E3–E5 timings.
- Re-run the benchmark scripts in `experiments/` to collect new measurements. The CSV records the experiment, volume, configuration, run number, elapsed seconds and timestamp.
