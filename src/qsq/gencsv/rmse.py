from . import genericcsv

# This file shows how to extend the GenericCSVMetriImplementation by an implementation extension

def rmseColumnPairToNumber(colA: list, colB: list):
	"""
	Calculates mean( (colA - colB)**2 ).

	:param colA: The first column.
	:param colB: The second column.
	:return: The result value.
	"""
	import numpy as np

	arrayA = np.array(colA)
	arrayB = np.array(colB)

	return float(np.mean((arrayA - arrayB) ** 2))


def rmseNumbersToMetric(colNumbers: list):
	"""
	Calculates sqrt( mean( all_input_values ))
	:param colNumbers: The column values as computed by rmseColumnPairToNumber()
	:return: The result value.
	"""
	import numpy as np
	return np.sqrt(np.mean(colNumbers))


genericcsv.GenericCSVMetricImplementation.addImplementationExtension(extension=genericcsv.GenericCSVMetricImplementation.ImplementationExtension(
	metricUcn="asam.net/qsq/metric/RMSE",
	implementationUcn="iosb.fraunhofer.de/qsq/metric/RMSE/PairedCSV",
	funColumnPairToNumber=rmseColumnPairToNumber,
	funNumbersToMetric=rmseNumbersToMetric
))
