# ASAM QSQ runner example implementation

This project provides a simple QSQ runner implementation for the [ASAM QSQ](https://www.asam.net/conferences-events/detail/asam-qsq/) standard.

Features:
* CSV file-based comparisons
* CSV comparison functions can be user-extended to implement diverse metrics
* Non-CSV metrics can also be extended
* CLI for running QSQ files
* Directory hashes calculated by `dirhash` according to the [dirhash](https://github.com/andhus/dirhash) standard

Limitations:
* No data source importers
* Nothing beyond CSV presently included
* No verification of metadata or schema

## Overview

The main directory in the [GitHub project](https://github.com/jrziehn/qsq-runner/) contains a sample QSQ project:

```
/
├─ reference/
│  ├─ 2026119_2112_38_OS1-128_122606005350.csv
├─ simulation/
│  ├─ 2026119_2112_38_OS1-128_122606005350_Simulated.csv
├─ example_BLANK.qsq.json
├─ example.qsq.json
├─ example_VER.qsq.json
```

Out of these three `.qsq.json` files, a typical "shipped" QSQ project should only contain a file corresponding to `example.qsq.json`. The others represent supported stages in the QSQ work process that are not strictly part of the standard:

* `example_BLANK.qsq.json`: An "unfinished" QSQ file (containing no file hashes or metric results), which the runner can turn into a fully-fledged, standard-compliant QSQ file.
* `example.qsq.json`: The standard-compliant QSQ file, which represents a "report" or "claim" that the provider of a simulation or data would provide.
* `example_VER.qsq.json`: A QSQ file with additional `runner*` keys stating the results of a run "in place". This file can be shipped as a report; however, these additional keys are not part of the standard.

## Usage

### Installation

Install from the [PyPI qsqrunner project](https://pypi.org/project/qsqrunner/) via

```
pip install qsqrunner
```

### Command line interface
#### Verify a given QSQ file

This is the standard-compliant use case.

A call to `qsqrunner -i example.qsq.json -v -r -o example_VER.qsq.json` means:

* Run the QSQ runner with...
  * `-i`: input QSQ file: `example.qsq.json` 
  * `-v`: verify that file
  * `-r`: print a human-readable report to console
  * `-o`: write the verification result to an "amended" JSON file

This prints:

```
Info: Computing new runner results.
Description: Comparison of simulated and recorded lidar detections of a target in a static scene.
    Reference path: reference/
    Simulation path: simulation/
        Metric: asam.net/qsq/metric/RMSE
        Implementation: iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV
        Params: {'columnNames': ['X1 (m)', 'Y1 (m)'], 'matching': 'alphabetical_files'}
        Metric value (reported): 0.08223375544668866
        Metric value uncertainty (reported): 0.01
        Metric report check: abs( 0.08223375544668866 - 0.08223375544668866) [less_equal] 0.01
        Verified: True
            Acceptance criterion: 0.08223375544668866 [less_equal] 20
            Accepted: True
```


#### Create a fully-fledged QSQ file from a blank template

This use case takes an unfinished QSQ file (not standard-compliant) and calculates the missing values to provide a full claim.

A call to `qsqrunner -i example_BLANK.qsq.json -r -p -o example.qsq.json` means:

* Run the QSQ runner with...
  * `-i`: input (unfinished) QSQ file: `example_BLANK.qsq.json`
  * `-r`: print a human-readable report to console
  * `-p`: prepare a full QSQ file
  * `-o`: write the full QSQ file to the JSON

This prints:

```
Info: Computing new runner results.
Description: Comparison of simulated and recorded lidar detections of a target in a static scene.
    Reference path: reference/
    Simulation path: simulation/
        Metric: asam.net/qsq/metric/RMSE
        Implementation: iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV
        Params: {'columnNames': ['X1 (m)', 'Y1 (m)'], 'matching': 'alphabetical_files'}
        Metric value (reported): 0.08223375544668866
        Metric value uncertainty (reported): None
```

**Important**: This stores "None" as uncertainty for the metric result. Uncertainty must therefore be overwritten by the provider of the QSQ file, based on their assumptions or expertise. Not explicitly setting an uncertainty will be considered as zero uncertainty and will break already on numerical variations.

The provided `example.qsq.json` file already contains a suitable manual update, replacing...
```json
"reportedUncertainty": null
```
by
```json
"reportedUncertainty": 0.01
```

#### Check a given QSQ file

The runner can also check a provided QSQ file without running metric computations (hashes are still calculated), and print a human-readable report.

A call to `qsqrunner -i example_VER.qsq.json -r` means:

* Run the QSQ runner with...
  * `-i`: input (amended) QSQ file: `example_VER.qsq.json`
  * `-r`: print a human-readable report to console
  * No other parameters: Do not compute our output anything else.

This prints:

```
Info: Rendering state of input file.
Description: Comparison of simulated and recorded lidar detections of a target in a static scene.
    Reference path: reference/
    Simulation path: simulation/
        Metric: asam.net/qsq/metric/RMSE
        Implementation: iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV
        Params: {'columnNames': ['X1 (m)', 'Y1 (m)'], 'matching': 'alphabetical_files'}
        Metric value (reported): 0.08223375544668866
        Metric value uncertainty (reported): 0.01
        Metric report check: abs( 0.08223375544668866 - 0.08223375544668866) [less_equal] 0.01
        Verified: True
            Acceptance criterion: 0.08223375544668866 [less_equal] 20
            Accepted: True
```

Note that, as stated in the first line, this runs no new metric calculations - it only outputs the results of previous runs, checks hashes and checks validity of input files for the metric.

#### Additional parameters

* `-q`: Quiet, mutes warnings and errors from console output
### Library

The package can also be used as a library. The following code provides a simple example:

```python
import qsqrunner
from qsqrunner.gencsv import GenericCSVMetricImplementation

runner = qsqrunner.Runner(verbose=True)

runner.registerImplementation(metricImplementationClass=GenericCSVMetricImplementation)

runner.load("example.qsq.json")

runner.run(verify=True, report=True, prepare=False, calculateHashes=True)

print(runner.data)
```

This prints both the report to the console, and the resulting dictionary structure.

## Related

* ✨ QSQ agentic AI workflow (Jonas Freyer): https://github.com/JMFIPEK/qsq-agent - Allows to prepare structured QSQ projects from unstructured data.  