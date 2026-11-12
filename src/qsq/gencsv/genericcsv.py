import dataclasses
import os
import warnings
from pathlib import Path
from typing import Callable

import pandas as pd

from .. import defs
from .. import imetric


class GenericCSVMetricProvider(imetric.IMetricProvider):
	"""
	Provides a basic class for comparing CSV files according to various metrics.
	Metrics must follow the pattern of g(f(colA, colB), f(colA, colB), ...), where f and g are arbitrary
	functions and colA, colB are matching columns from the respective input files.
	"""

	@dataclasses.dataclass
	class Comparator:
		ucn: str
		funColumnPairToNumber: Callable[[list, list], float]
		funNumbersToMetric: Callable[[list], float]

	comparators = dict()

	def __init__(self, parameterDict: dict):
		self.columnNamesList = parameterDict["columnNames"]
		self.comparator = parameterDict["comparator"]

	@classmethod
	def addComparator(cls, comparator: Comparator):
		if comparator.ucn in cls.comparators:
			raise RuntimeError("Trying to add comparator with already existing UCN " + comparator.ucn + ".")

		cls.comparators[comparator.ucn] = comparator

	def process(self, rootPath: str, onlyCheck: bool = False) -> float:

		pathListA = list(Path(os.path.join(rootPath, defs.INPUT_A_FOLDER_NAME)).glob('*.csv'))
		pathListB = list(Path(os.path.join(rootPath, defs.INPUT_B_FOLDER_NAME)).glob('*.csv'))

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
			warnings.warn("Input check found identical CSV counts and no matching filenames. Will compare in alphabetic order.", RuntimeWarning)
			compareIntersection = False
		elif lenIntersection > 0:
			# Some matching filenames
			warnings.warn("Input check found some but not all matching filenames. Will only compare the matching filenames.", RuntimeWarning)
			compareIntersection = True
		else:
			# Disjoint filenames, different numbers
			raise RuntimeError("Input check found different numbers of CSV files and no matching names. Aborting.")

		filePairs = []
		if compareIntersection:

			for filename in intersection:
				# Reconstruct corresponding filenames in folder structure:
				pathFileA = os.path.join(defs.INPUT_A_FOLDER_NAME, filename)
				pathFileB = os.path.join(defs.INPUT_B_FOLDER_NAME, filename)

				filePairs.append((pathFileA, pathFileB))
		else:
			filePairs = list(zip(pathListA, pathListB))

		for pair in filePairs:

			dfA = pd.read_csv(pair[0])
			dfB = pd.read_csv(pair[1])

			lengthA = dfA.shape[0]
			lengthB = dfB.shape[0]

			if lengthA != lengthB:
				raise RuntimeError("Input check found found CSV files of different lengths:" + str(lengthA) + " vs. " + str(lengthB))

			if self.comparator not in self.comparators:
				raise RuntimeError("Input check expected comparator with unknown UCN " + self.comparator + ". Aborting.")

			comparator = self.comparators[self.comparator]

			columnValues = []

			for c in self.columnNamesList:

				if c not in dfA:
					raise RuntimeError("Input check did not find column " + c + " in file " + pair[0] + ". Aborting.")
				if c not in dfB:
					raise RuntimeError("Input check did not find column " + c + " in file " + pair[1] + ". Aborting.")

				if not onlyCheck:
					columnValues.append(comparator.funColumnPairToNumber(list(dfA[c]), list(dfB[c])))

			metric = comparator.funNumbersToMetric(columnValues)

			return metric
