from . import genericcsv


def rmseColumnPairToNumber(colA: list, colB: list):
	import numpy as np

	arrayA = np.array(colA)
	arrayB = np.array(colB)

	return float(np.mean((arrayA - arrayB) ** 2))


def rmseNumbersToMetric(colNumbers: list):
	import numpy as np
	return np.sqrt(np.mean(colNumbers))


genericcsv.GenericCSVMetricProvider.addComparator(comparator=genericcsv.GenericCSVMetricProvider.Comparator(
	ucn="RMSE",
	funColumnPairToNumber=rmseColumnPairToNumber,
	funNumbersToMetric=rmseNumbersToMetric
))
