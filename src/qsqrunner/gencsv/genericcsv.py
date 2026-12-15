import dataclasses
import os

try:
	from typing import override
except ImportError:
	from typing_extensions import override

from pathlib import Path
from typing import Callable

import pandas as pd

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

	def __init__(self):
		self.funWarn = None
		self.funErr = None

	@override
	def setMessageFunctions(self, funWarn: Callable[[str], None], funErr: Callable[[str], None]):
		self.funWarn = funWarn
		self.funErr = funErr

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
	@override
	def getImplementationUcns(cls) -> list:
		"""
		Get UCNs for specific implementations.

		:return: A list of supported specific implementations
		"""
		return [value.implementationUcn for _, value in cls.implementationExtensions.items()]

	@classmethod
	@override
	def getMetricUcns(cls) -> list:
		"""
		Get UCNs for metrics offered by specific implementations.

		:return: A list of supported metrics
		"""
		return list(set([value.metricUcn for _, value in cls.implementationExtensions.items()]))

	@classmethod
	def addImplementationExtension(cls, extension: ImplementationExtension):
		"""
		Register an implementation extension.

		This function is specific to the GenericCSVMetricImplementation. It allows to register new concrete metrics
		based on the "generic" CSV processing framework provided by GenericCSVMetricImplementation.

		Without such extensions, the GenericCSVMetricImplementation does not provide any concrete metrics.

		:param extension: The implementation extension
		"""
		if extension.implementationUcn in cls.implementationExtensions:
			raise RuntimeError("Trying to add extension with already existing implementation UCN " + extension.implementationUcn + ".")

		cls.implementationExtensions[extension.implementationUcn] = extension

	@classmethod
	@override
	def getMetricUcnForImplementation(cls, implementationUcn: str):
		"""
		Provide the metric UCN that a implementation with a given UCN offers.

		:param implementationUcn: The UCN of the implementation
		:return: The UCN of the corresponding metric or None if implementation not found
		"""

		entry = cls.implementationExtensions.get(implementationUcn)

		if entry is None:
			return None
		else:
			return entry.metricUcn

	@override
	def process(self, implementationUcn: str, rootPath: str, referencePath: str, simulationPath: str, params: dict, onlyCheck: bool) -> float | None:
		"""
		Calculate the applicable metric(s) on the input data.

		:param simulationPath: Path to the simulation data, relative to the root path
		:param referencePath: Path to the reference data, relative to the root path
		:param implementationUcn: The UCN of the metric implementation that shall be computed.
		:param rootPath: The root path of the QSQ project
		:param params: The JSON dictionary of parameters.
		:param onlyCheck: Do not calculate metric, only check validity of input data
		:return: The metric value, or None if onlyCheck is True
		"""

		columnNamesList = params.get("columnNames")

		if columnNamesList is None:
			self.funErr("Parameter columnNames missing, aborting.")
			return None

		fileMatching = params.get("matching")

		if fileMatching is None:
			self.funWarn("No comparison given, assuming alphabetical_files")
			fileMatching = "alphabetical_files"

		if fileMatching not in ["matching_files", "alphabetical_files", "all_files"]:
			self.funErr("Invalid file matching parameter " + str(fileMatching) + " found, aborting.")
			return None

		pathListRef = sorted(list(Path(os.path.join(rootPath, referencePath)).glob('*.csv')))
		pathListSim = sorted(list(Path(os.path.join(rootPath, simulationPath)).glob('*.csv')))

		filenameListRef = [os.path.basename(x) for x in pathListRef]
		filenameListSim = [os.path.basename(x) for x in pathListSim]

		intersection = set(filenameListRef).intersection(set(filenameListSim))

		lenIntersection = len(intersection)
		lenListRef = len(filenameListRef)
		lenListSim = len(filenameListSim)

		if lenListRef == 0:
			self.funErr("No CSV files in reference path. Aborting.")
			return None

		if lenListSim == 0:
			self.funErr("No CSV files in simulation path. Aborting.")
			return None

		if fileMatching == "all_files":
			if lenIntersection == lenListRef and lenIntersection == lenListSim:
				# The same CSV files exist in both directories.
				compareIntersection = True
			else:
				self.funErr("Comparison is " + fileMatching + ", but folders contain different files. Aborting.")
				return None
		elif fileMatching == "alphabetical_files":
			if lenListRef == lenListSim:
				compareIntersection = False
			else:
				self.funErr("Comparison is " + fileMatching + ", but folders contain different counts of files. Aborting.")
				return None
		else:
			if lenIntersection > 0:
				compareIntersection = True
			else:
				self.funErr("Comparison is " + fileMatching + ", but folders contain no matching files. Aborting.")
				return None

		filePairs = []
		if compareIntersection:

			for filename in sorted(intersection):
				# Reconstruct corresponding filenames in folder structure:
				pathFileA = os.path.join(rootPath, referencePath, filename)
				pathFileB = os.path.join(rootPath, simulationPath, filename)

				filePairs.append((pathFileA, pathFileB))
		else:
			filePairs = list(zip(pathListRef, pathListSim))

		if implementationUcn not in self.implementationExtensions:
			self.funErr("Input check expected implementation with unknown UCN " + implementationUcn + ". Aborting.")
			return None

		implementation = self.implementationExtensions[implementationUcn]

		columnValues = []

		for pair in filePairs:

			dfA = pd.read_csv(pair[0])
			dfB = pd.read_csv(pair[1])

			lengthA = dfA.shape[0]
			lengthB = dfB.shape[0]

			if lengthA != lengthB:
				self.funErr("Input check found CSV files of different lengths:" + str(lengthA) + " vs. " + str(lengthB))
				return None

			for c in columnNamesList:

				if c not in dfA:
					self.funErr("Input check did not find column " + c + " in file " + str(pair[0]) + ". Aborting.")
					return None
				if c not in dfB:
					self.funErr("Input check did not find column " + c + " in file " + str(pair[1]) + ". Aborting.")
					return None

				if not onlyCheck:
					columnValues.append(implementation.funColumnPairToNumber(list(dfA[c]), list(dfB[c])))

		if not onlyCheck:
			metric = implementation.funNumbersToMetric(columnValues)
			return metric
		else:
			return None
