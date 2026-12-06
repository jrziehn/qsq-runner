import json
import os
import dirhash


class Runner:
	class IndentationHelper:
		def __init__(self, owner, indent: int = 1):
			self.owner = owner
			self.indent = indent
			self.owner.reportIndent += self.indent

		def __del__(self):
			self.owner.reportIndent -= self.indent

	def __init__(self, verbose: bool):
		self.data = None
		self.rootPath = None
		self.implementations = dict()
		self.verbose = verbose
		self.reportIndent = 0

	def load(self, filename: str):

		head, _ = os.path.split(filename)

		self.rootPath = head

		with open(filename) as jsonData:
			self.data = json.load(jsonData)

	def printError(self, string: str, warning: bool = False):
		if self.verbose:
			print("ERROR: " + string)

	def printWarning(self, string: str):
		if self.verbose:
			print("WARNING: " + string)

	def printReport(self, field: str, value):
		print(" " * self.reportIndent * 4 + field + ": " + str(value))

	def registerImplementation(self, metricImplementationClass):

		implementationUcns = metricImplementationClass.getImplementationUcns()

		for u in implementationUcns:
			self.implementations[u] = metricImplementationClass

	def checkFolderInfo(self, rootType: str, folderInfo: dict) -> bool:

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

		if reportedHash:
			if hashAlgorithm:
				calculatedHash = dirhash.dirhash(fullPath, hashAlgorithm)

				if calculatedHash != reportedHash:
					folderInfo["runnerVerified"] = False
					folderInfo["runnerVerifiedInfo"] = "Hash mismatch, calculated " + calculatedHash

					self.printError(baseWarningString + "Mismatch in hashes, reported " + reportedHash + ", calculated " + calculatedHash + ".")
					return False
			else:
				folderInfo["runnerVerified"] = False
				folderInfo["runnerVerifiedInfo"] = "Found hash, but no hash algorith."
				self.printError(baseWarningString + "Found hash, but no hash algorithm.")
				return False
		else:
			folderInfo["runnerVerified"] = False
			folderInfo["runnerVerifiedInfo"] = "No hash given, cannot verify data validity."
			self.printWarning(baseWarningString + "No hash given, cannot verify data validity.")
			return True

		folderInfo["runnerVerified"] = True
		return True

	def run(self, compute: bool = True, report: bool = False) -> None:

		if self.data is None:
			raise RuntimeError("No valid input data loaded.")

		description = self.data["metadata"]["description"]

		if report:
			self.printReport("Description", description)

		for comp in self.data["comparisons"]:

			_ = self.IndentationHelper(self)

			reference = comp.get("reference")

			if reference is None:
				raise RuntimeError("No reference data given.")

			simulation = comp.get("simulation")

			if simulation is None:
				raise RuntimeError("No simulation data given.")

			if reference["preprocessing"] != "NOOP" or simulation["preprocessing"] != "NOOP":
				self.printWarning("Unknown preprocessing type " + str(reference["preprocessing"]) + ". Currently only NOOP is supported. Skipping comparison.")
				continue

			folderOkay = self.checkFolderInfo(rootType="reference", folderInfo=reference)

			if not folderOkay:
				self.printError("Skipping comparison.")
				continue

			folderOkay = self.checkFolderInfo(rootType="simulation", folderInfo=simulation)

			if not folderOkay:
				self.printError("Skipping comparison.")
				continue

			referencePath = reference["path"]
			simulationPath = simulation["path"]

			if report:
				self.printReport("Reference path", referencePath)
				self.printReport("Simulation path", simulationPath)

			for metric in comp["metrics"]:
				_ = self.IndentationHelper(self)

				metricUcn = metric["ucn"]
				metricImplementationUcn = metric["implementation"]
				params = metric["params"]
				reported = metric["result"]["reportedQuantification"]
				reportedUncertainty = metric["result"]["reportedUncertainty"]
				acceptance = metric["acceptance"]

				if report:
					self.printReport("Metric", metricUcn)
					self.printReport("Implementation", metricImplementationUcn)
					self.printReport("Params", params)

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
					resultValue = implementation.process(implementationUcn=metricImplementationUcn, rootPath=self.rootPath, simulationPath=simulationPath, referencePath=referencePath, params=params, onlyCheck=not compute)

				if compute:
					if resultValue is None:
						metric["runnerValue"] = None
						metric["runnerVerified"] = False
					else:
						metric["runnerValue"] = float(resultValue)
						# Explicit conversion to bool required in case of np.bool etc.
						metric["runnerVerified"] = bool(abs(resultValue - reported) <= reportedUncertainty)

				if report:
					runnerMetricValue = metric["runnerValue"]
					runnerVerified = metric["runnerVerified"]

					self.printReport("Metric value", str(runnerMetricValue))
					self.printReport("Metric report check", "abs( " + str(runnerMetricValue) + " - " + str(reported) + ") [less_equal] " + str(reportedUncertainty))
					self.printReport("Verified", runnerVerified)

				if metric.get("runnerValue") is not None and acceptance is not None:
					for acc in acceptance:
						_ = self.IndentationHelper(self)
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
							elif operator == "unequal":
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
