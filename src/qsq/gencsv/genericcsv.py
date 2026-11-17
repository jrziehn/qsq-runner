import dataclasses
import os
import warnings
from pathlib import Path
from typing import Callable

import pandas as pd

from .. import defs
from .. import imetric


class GenericCSVMetricImplementation(imetric.IMetricImplementation):
	"""
	Provides a basic class for comparing CSV files according to various metrics.

	Specific metrics can be added dynamically through adding "implementation extensions" on CSV files.
	Extensions must follow the pattern of g(f(colA, colB), f(colA, colB), ...), where f and g are arbitrary
	functions and colA, colB are matching columns from the respective input files.

	Attributes:
		implementationExtensions A dictionary from implementation UCNs in the extensions to extension structs
	"""

	@dataclasses.dataclass
	class ImplementationExtension:
		"""
		Provides all information about a specific implementation extension that implements a concrete
		metric based on the "generic" metric implementation.

		Attributes:
			metricUcn              The UCN of the metric that the specific implementation implements
			implementationUcn            The UCN of the specific implementation implementation
			funColumnPairToNumber  A function that maps matching column pairs from CSV files to a float
			funNumbersToMetric     A function that aggregates a list of column values to a metric float
		"""
		metricUcn: str
		implementationUcn: str
		funColumnPairToNumber: Callable[[list, list], float]
		funNumbersToMetric: Callable[[list], float]

	implementationExtensions = dict()



	@classmethod
	def getImplementationUcns(cls) -> list:
		"""
		Get UCNs for specific implementations.

		:return: A list of supported specific implementations
		"""
		return [value.implementationUcn for _, value in cls.implementationExtensions.items()]

	@classmethod
	def getMetricUcns(cls) -> list:
		"""
		Get UCNs for metrics offered by specific implementations.

		:return: A list of supported metrics
		"""
		return list(set([value.metricUcn for _, value in cls.implementationExtensions.items()]))

	@classmethod
	def addImplementationExtension(cls, extension: ImplementationExtension):
		if extension.implementationUcn in cls.implementationExtensions:
			raise RuntimeError("Trying to add extension with already existing implementation UCN " + extension.implementationUcn + ".")

		cls.implementationExtensions[extension.implementationUcn] = extension

	@classmethod
	def getMetricUcnForImplementation(cls, implementationUcn : str):

		entry = cls.implementationExtensions.get(implementationUcn)

		if entry is None:
			return None
		else:
			return entry.metricUcn


	def process(self, implementationUcn : str, rootPath: str, params : dict, onlyCheck: bool = False, quiet: bool = False) -> float|None:
		"""
		Compute the metric on the specific parameters in the root path.

		:param rootPath: The path in which the QSQ structure lies
		:param params: The parameters in the JSON QSQ
		:param onlyCheck: Do not compute a metric, only check requirements
		:param quiet: Do not emit warnings or messages, only stop on exceptions
		:return: The metric value
		"""

		columnNamesList = params["columnNames"]

		pathListA = sorted(list(Path(os.path.join(rootPath, defs.INPUT_A_FOLDER_NAME)).glob('*.csv')))
		pathListB = sorted(list(Path(os.path.join(rootPath, defs.INPUT_B_FOLDER_NAME)).glob('*.csv')))

		filenameListA = [os.path.basename(x) for x in pathListA]
		filenameListB = [os.path.basename(x) for x in pathListB]

		intersection = set(filenameListA).intersection(set(filenameListB))

		lenIntersection = len(intersection)
		lenListA = len(filenameListA)
		lenListB = len(filenameListB)

		if lenIntersection == lenListA and lenIntersection == lenListB:
			# The same CSV files exist in both directories.
			compareIntersection = True
		elif lenIntersection == 0 and lenListA == lenListB:
			# Disjoint filenames but same count
			if not quiet:
				warnings.warn("Input check found identical CSV counts and no matching filenames. Will compare in alphabetic order.", RuntimeWarning)
			compareIntersection = False
		elif lenIntersection > 0:
			# Some matching filenames
			if not quiet:
				warnings.warn("Input check found some but not all matching filenames. Will only compare the matching filenames.", RuntimeWarning)
			compareIntersection = True
		else:
			# Disjoint filenames, different numbers
			raise RuntimeError("Input check found different numbers of CSV files and no matching names. Aborting.")

		filePairs = []
		if compareIntersection:

			for filename in sorted(intersection):
				# Reconstruct corresponding filenames in folder structure:
				pathFileA = os.path.join(rootPath, defs.INPUT_A_FOLDER_NAME, filename)
				pathFileB = os.path.join(rootPath, defs.INPUT_B_FOLDER_NAME, filename)

				filePairs.append((pathFileA, pathFileB))
		else:
			filePairs = list(zip(pathListA, pathListB))

		if implementationUcn not in self.implementationExtensions:
			raise RuntimeError("Input check expected implementation with unknown UCN " + implementationUcn + ". Aborting.")

		implementation = self.implementationExtensions[implementationUcn]

		columnValues = []

		for pair in filePairs:

			dfA = pd.read_csv(pair[0])
			dfB = pd.read_csv(pair[1])

			lengthA = dfA.shape[0]
			lengthB = dfB.shape[0]

			if lengthA != lengthB:
				raise RuntimeError("Input check found CSV files of different lengths:" + str(lengthA) + " vs. " + str(lengthB))

			for c in columnNamesList:

				if c not in dfA:
					raise RuntimeError("Input check did not find column " + c + " in file " + str(pair[0]) + ". Aborting.")
				if c not in dfB:
					raise RuntimeError("Input check did not find column " + c + " in file " + str(pair[1]) + ". Aborting.")

				if not onlyCheck:
					columnValues.append(implementation.funColumnPairToNumber(list(dfA[c]), list(dfB[c])))

		if not onlyCheck:
			metric = implementation.funNumbersToMetric(columnValues)
			return metric
		else:
			return None
