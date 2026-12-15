import importlib.metadata
import json
import os
from contextlib import contextmanager
import inspect
import datetime
from typing import Iterator

import dirhash

from qsqrunner import imetric


class Runner:
	def __init__(self, verbose: bool):
		"""
		Constructor.

		:param verbose: If True, write warnings and errors to the console.
		"""
		self.data = None
		self.rootPath = None
		self.implementations = dict()
		self.verbose = verbose
		self.reportIndent = 0

	@contextmanager
	def indented(self, n: int = 1) -> Iterator[None]:
		"""
		Helper to indent report outputs within nested structures.

		:param n: Indentation depth to be added.
		"""
		self.reportIndent += n
		try:
			yield
		finally:
			self.reportIndent -= n

	@classmethod
	def stripRunnerKeys(cls, node):
		"""
		Remove all keys from a JSON dictionary that start with 'runner',
		to clear JSON results from previous runner passes on the
		same file.
		:param node: The root node of the JSON dictionary
		:return: True iff any deletions took place
		"""
		didDelete = False
		if isinstance(node, dict):
			for key in [k for k in node if k.startswith("runner")]:
				didDelete = True
				del node[key]
			for value in node.values():
				didDelete |= cls.stripRunnerKeys(value)
		elif isinstance(node, list):
			for item in node:
				didDelete |= cls.stripRunnerKeys(item)

		return didDelete

	def load(self, filename: str) -> None:
		"""
		Load a JSON file to runner data.
		:param filename: The filename of the JSON file.
		"""

		head, _ = os.path.split(filename)

		self.rootPath = head

		with open(filename, encoding="utf-8") as jsonData:
			self.data = json.load(jsonData)

	def printError(self, string: str) -> None:
		"""
		Print an error message to the console if in verbose mode.
		:param string: The error message.
		"""
		if self.verbose:
			print("ERROR: " + string)

	def printWarning(self, string: str) -> None:
		"""
		Print a warning message to the console if in verbose mode.
		:param string: The warning message.
		"""
		if self.verbose:
			print("WARNING: " + string)

	def printReport(self, field: str, value) -> None:
		"""
		Print a report field/value pair to the console.
		:param field: The field name.
		:param value: The value - will be converted to str before printing.
		"""
		print(" " * self.reportIndent * 4 + field + ": " + str(value))

	def registerImplementation(self, metricImplementationClass: type[imetric.IMetricImplementation]):
		"""
		Register a metric implementation class for all implementation UCNs it provides.

		:param metricImplementationClass: A class (not an instance) derived from IMetricImplementation.
		"""
		if not (isinstance(metricImplementationClass, type)
				and issubclass(metricImplementationClass, imetric.IMetricImplementation)):
			raise TypeError("Expected a subclass of IMetricImplementation, got " + repr(metricImplementationClass) + ".")

		if inspect.isabstract(metricImplementationClass):
			raise TypeError(metricImplementationClass.__name__ + " does not implement all abstract methods of IMetricImplementation.")

		for u in metricImplementationClass.getImplementationUcns():
			self.implementations[u] = metricImplementationClass

	def checkFolderInfo(self, rootType: str, folderInfo: dict, calculateHashes : bool, prepare : bool) -> bool:
		"""
		Checks a folder information JSON dictionary (specifically either the "simulation" or the "reference" structures in QSQ) for validity.

		This includes:
		* Does the path exist?
		* Is the path non-empty?
		* Calculate hashes and either verify against given hashes, or, for prepare = True, set them.

		Note that a non-empty path does not imply that a metric implementation finds the specific required files there. This check needs to be implemented on the metric side.

		:param rootType: "simulation" or "reference". Used for reporting only.
		:param folderInfo: The folder information dictionary
		:param calculateHashes: If True, hashes are calculated.
		:param prepare: If True, calculated hashes are not used for checking against reported hashes, but are used to *define* reported hashes. Assumes calculateHashes==True.
		:return: True iff no breaking issues were found and the calculation can continue. This includes cases when no hash is provided, but excludes cases when the hash is given and failed verification.
		"""

		if prepare and not calculateHashes:
			raise AssertionError("checkFolderInfo called to 'prepare' without 'calculateHashes'. This would have no effect.")

		baseWarningString = "Checking input " + rootType + ": "

		path = folderInfo.get("path")

		if path is None:
			self.printError(baseWarningString + "No folder path given.")
			return False

		fullPath = os.path.join(self.rootPath, path)

		if not os.path.exists(fullPath):
			self.printError(baseWarningString + "Path does not exist: " + fullPath)
			return False

		numFiles = len([name for name in os.listdir(fullPath) if os.path.isfile(os.path.join(fullPath, name))])

		if numFiles == 0:
			self.printError(baseWarningString + "No files in folder.")
			return False

		reportedHash = folderInfo.get("hash")
		hashAlgorithm = folderInfo.get("hashAlgorithm")

		if prepare:
			if hashAlgorithm:
				calculatedHash = dirhash.dirhash(fullPath, hashAlgorithm)
				folderInfo["hash"] = calculatedHash
			else:
				self.printWarning("No hash function given during preparation, will not calculate hashes.")
		else:
			if calculateHashes:
				if reportedHash:
					if hashAlgorithm:
						calculatedHash = dirhash.dirhash(fullPath, hashAlgorithm)

						if calculatedHash.lower() != reportedHash.lower():
							folderInfo["runnerVerified"] = False
							folderInfo["runnerVerifiedInfo"] = "Hash mismatch, calculated " + calculatedHash

							self.printError(baseWarningString + "Mismatch in hashes, reported " + reportedHash + ", calculated " + calculatedHash + ".")
							return False
					else:
						folderInfo["runnerVerified"] = False
						folderInfo["runnerVerifiedInfo"] = "Found hash, but no hash algorithm."
						self.printError(baseWarningString + "Found hash, but no hash algorithm.")
						return False
				else:
					folderInfo["runnerVerified"] = False
					folderInfo["runnerVerifiedInfo"] = "No hash given, cannot verify data validity."
					self.printWarning(baseWarningString + "No hash given, cannot verify data validity.")
					return True

				folderInfo["runnerVerified"] = True
		return True

	def run(self, verify: bool = True, report: bool = False, prepare: bool = False, calculateHashes : bool = True) -> None:
		"""
		Run the runner.

		:param verify: If True, expect input to contain reported claims and verify these claims in the run.
		:param report: If True, print report data to the console.
		:param prepare: If True, expect input to NOT contain reported claims - use the run to establish these.
		:param calculateHashes: If True, calculates the hashes of data folders.
		"""

		compute = verify or prepare

		if report:
			if compute:
				self.printReport("Info", "Computing new runner results.")
			else:
				self.printReport("Info", "Rendering state of input file.")

		if self.data is None:
			raise RuntimeError("No valid input data loaded.")

		if compute:
			didDelete = self.stripRunnerKeys(self.data)
			if didDelete:
				self.printWarning("Found previous runner* keys in input file. Those keys were deleted in the run and will not be carried to the output JSON. New keys will be calculated in this run.")

		if "metadata" not in self.data:
			self.data["metadata"] = dict()

		metadata = self.data["metadata"]

		if compute:
			try:
				metadata["creationTool"] = "qsqrunner " + importlib.metadata.version("qsqrunner")
			except importlib.metadata.PackageNotFoundError:
				metadata["creationTool"] = "qsqrunner"
				
			metadata["creationDate"] = datetime.datetime.now().isoformat()

		description = metadata.get("description")

		if report:
			self.printReport("Description", description)

		for comp in self.data["comparisons"]:

			with self.indented():

				reference = comp.get("reference")

				if reference is None:
					raise RuntimeError("No reference data given.")

				simulation = comp.get("simulation")

				if simulation is None:
					raise RuntimeError("No simulation data given.")

				if reference["preprocessing"] != "NOOP" or simulation["preprocessing"] != "NOOP":
					self.printWarning("Unknown preprocessing type " + str(reference["preprocessing"]) + ". Currently only NOOP is supported. Skipping comparison.")
					continue

				folderOkay = self.checkFolderInfo(rootType="reference", folderInfo=reference, prepare=prepare and calculateHashes, calculateHashes=calculateHashes)

				if not folderOkay:
					self.printError("Skipping comparison.")
					continue

				folderOkay = self.checkFolderInfo(rootType="simulation", folderInfo=simulation, prepare=prepare and calculateHashes, calculateHashes=calculateHashes)

				if not folderOkay:
					self.printError("Skipping comparison.")
					continue

				referencePath = reference["path"]
				simulationPath = simulation["path"]

				if report:
					self.printReport("Reference path", referencePath)
					self.printReport("Simulation path", simulationPath)

				for metric in comp["metrics"]:

					with self.indented():

						metricUcn = metric["ucn"]
						metricImplementationUcn = metric["implementation"]
						params = metric.get("params") or dict()

						if report:
							self.printReport("Metric", metricUcn)
							self.printReport("Implementation", metricImplementationUcn)
							self.printReport("Params", params)

						result = metric.get("result")

						if result is None and prepare:
							metric["result"] = dict()
							result = metric["result"]
							reported = None
							reportedUncertainty = None
						elif result is None and not prepare:
							self.printWarning("No result provided and not running in 'prepare' mode. Skipping.")
							continue
						else:
							reported = result.get("reportedQuantification")
							reportedUncertainty = result.get("reportedUncertainty")

						if reportedUncertainty is None:
							reportedUncertainty = 0

						acceptance = metric.get("acceptance") or list()

						if metricImplementationUcn not in self.implementations:
							self.printError("Unknown metric implementation UCN: " + metricImplementationUcn)
							continue

						MetricImplementationClass = self.implementations[metricImplementationUcn]

						implementation = MetricImplementationClass()
						implementation.setMessageFunctions(funWarn=self.printWarning, funErr=self.printError)

						providedMetric = implementation.getMetricUcnForImplementation(metricImplementationUcn)

						if not providedMetric == metricUcn:
							self.printWarning("Metric implementation " + metricImplementationUcn + " does not provide metric " + metricUcn + ". Skipping comparison.")
							resultValue = None
						else:
							resultValue = implementation.process(implementationUcn=metricImplementationUcn,
																 rootPath=self.rootPath,
																 simulationPath=simulationPath,
																 referencePath=referencePath,
																 params=params,
																 onlyCheck=not compute)

						if verify:
							if resultValue is None:
								metric["runnerValue"] = None
								metric["runnerVerified"] = False
								metric["runnerVerifiedInfo"] = "Invalid metric value calculated by runner."
							else:
								metric["runnerValue"] = float(resultValue)
								# Explicit conversion to bool required in case of np.bool etc.
								if reported is None:
									metric["runnerVerified"] = False
									metric["runnerVerifiedInfo"] = "No reported value provided."
								else:
									metric["runnerVerified"] = bool(abs(resultValue - reported) <= reportedUncertainty)
						elif prepare:
							if resultValue is None:
								reported = None
								reportedUncertainty = None
								result["reportedQuantification"] = reported
								result["reportedUncertainty"] = reportedUncertainty
							else:
								reported = float(resultValue)
								reportedUncertainty = None
								result["reportedQuantification"] = reported
								result["reportedUncertainty"] = reportedUncertainty

						if report:
							self.printReport("Metric value (reported)", str(reported))
							self.printReport("Metric value uncertainty (reported)", str(reportedUncertainty))

							runnerMetricValue = metric.get("runnerValue")

							if runnerMetricValue is not None:
								runnerVerified = metric.get("runnerVerified")
								self.printReport("Metric report check", "abs( " + str(runnerMetricValue) + " - " + str(reported) + ") [less_equal] " + str(reportedUncertainty))
								self.printReport("Verified", runnerVerified)

						if metric.get("runnerValue") is not None and acceptance is not None:
							for acc in acceptance:

								with self.indented():

									threshold = acc["threshold"]
									operator = acc["operator"]
									absolute = acc.get("absolute")

									if compute:
										if absolute is None or absolute not in [True, False]:
											self.printWarning("Acceptance criterion has invalid value for 'absolute', assuming false.")
											absolute = False

										if absolute:
											compareValue = abs(resultValue)
										else:
											compareValue = resultValue

										acc["runnerCompareValue"] = compareValue

										if operator == "equal":
											accept = compareValue == threshold
										elif operator == "less_equal":
											accept = compareValue <= threshold
										elif operator == "greater_equal":
											accept = compareValue >= threshold
										elif operator == "less":
											accept = compareValue < threshold
										elif operator == "greater":
											accept = compareValue > threshold
										elif operator in ("not_equal", "unequal"):  # "unequal" kept for files written before the schema used "not_equal"
											accept = compareValue != threshold
										else:
											self.printError("Unknown acceptance operator " + str(operator))
											continue

										if accept:
											acc["runnerVerified"] = True
										else:
											acc["runnerVerified"] = False

									if report:

										if acc.get("runnerCompareValue") is None or acc.get("runnerVerified") is None:
											continue

										runnerCompareValue = acc["runnerCompareValue"]
										runnerVerified = acc["runnerVerified"]

										self.printReport("Acceptance criterion", str(runnerCompareValue) + " [" + operator + "] " + str(threshold))
										self.printReport("Accepted", runnerVerified)