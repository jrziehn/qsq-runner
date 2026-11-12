from . import genericcsv

# This file shows how to extend the GenericCSVMetricProvider by a provider extension

def rmseColumnPairToNumber(colA: list, colB: list):
	import numpy as np

	arrayA = np.array(colA)
	arrayB = np.array(colB)

	return float(np.mean((arrayA - arrayB) ** 2))


def rmseNumbersToMetric(colNumbers: list):
	import numpy as np
	return np.sqrt(np.mean(colNumbers))


genericcsv.GenericCSVMetricProvider.addProviderExtension(extension=genericcsv.GenericCSVMetricProvider.ProviderExtension(
	metricUcn="asam.net/qsq/metric/RMSE",
	providerUcn="iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV",
	funColumnPairToNumber=rmseColumnPairToNumber,
	funNumbersToMetric=rmseNumbersToMetric
))
