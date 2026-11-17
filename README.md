# QSQ runner example implementation

This project provides a simple QSQ runner implementation.

Features:
* CSV file-based comparisons
* CSV comparison functions can be user-extended to implement diverse metrics
* Non-CSV metrics can also be extended
* CLI for running QSQ files

Limitations:
* No data source importers
* Nothing beyond CSV

## Usage

The main directory contains a sample QSQ project:

```
/
├─ inputA/
│  ├─ 2026119_2112_38_OS1-128_122606005350.csv
├─ inputB/
│  ├─ 2026119_2112_38_OS1-128_122606005350_Simulated.csv
├─ mytest.qsq.json
```

A call to `qsqrun.py -i ../mytest.qsq.json` will provide the following output:

```
==== Comparison 0 ====
Metric result = 0.08223375544668866
Reported = 0.05 +/- 0.02
Status = FAIL


==== Comparison 1 ====
No result computed. Check log for details.


==== Comparison 2 ====
Metric result = 0.03863525033654871
Reported = 0.02 +/- 0.02
Status = PASS
```

The relevant parts of the QSQ file are:

```json
{
  "comparisons": [
    {
      "metric": {
        "ucn":"asam.net/qsq/metric/RMSE",
        "implementation" : "iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV",
        "params": {
          "columnNames" : ["X1 (m)", "Y1 (m)"]
        }
      },
      "measurement": {
        "type": "NOOP"
      },
      "simulation": {
        "type": "NOOP"
      },
      "result": {
        "reportedQuantification": 0.05,
        "uncertainty": 0.02
      }
    },
    {
      "metric": {
        "ucn":"asam.net/qsq/metric/FrechetInceptionDistance",
        "implementation" : "iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV",
        "params": {
          "columnNames" : ["Z1 (m)"]
        }
      },
      "measurement": {
        "type": "NOOP"
      },
      "simulation": {
        "type": "NOOP"
      },
      "result": {
        "reportedQuantification": 0.03,
        "uncertainty": 0.02
      }
    },
    {
      "metric": {
        "ucn":"asam.net/qsq/metric/RMSE",
        "implementation" : "iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV",
        "params": {
          "columnNames" : ["Z1 (m)"]
        }
      },
      "measurement": {
        "type": "NOOP"
      },
      "simulation": {
        "type": "NOOP"
      },
      "result": {
        "reportedQuantification": 0.02,
        "uncertainty": 0.02
      }
    }
  ]
}
```



The following happens:

* The runner finds that it does not have to download / create / ... the input data. It is already lying in the folders indicated by "no-op".

* The runner finds that it must apply the function `"iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV"` to the folder for each comparison.

* This implements the (theoretical) concept of the metric of unique class name (UCN) `"asam.net/qsq/metric/RMSE"` (which could also be applied to non-CSV files). It will check whether the possibly highly domain-specific implementations actually provide this RMSE principle. If not (comparison case #1, where it is claimed that this function provides Frechet Inception Distance), an error is raised.

* The runner finds that the same number of files exist but with non-matching names. It therefore assumes that the files must be matched alphabetically, to support filenames that end on "_simulated.csv" or something.



