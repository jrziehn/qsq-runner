import dataclasses
import json
import os
import warnings

class Runner:
	@dataclasses.dataclass
	class Result:
		value: float | None = None
		reported: float | None = None
		uncertainty: float | None = None

	def __init__(self):
		self.data = None
		self.folder = None
		self.implementations = dict()


	def load(self, filename: str):

		head, tail = os.path.split(filename)

		self.folder = head

		with open(filename) as jsonData:
			self.data = json.load(jsonData)

	def registerImplementation(self, metricImplementationClass):

		implementationUcns = metricImplementationClass.getImplementationUcns()

		for u in implementationUcns:
			self.implementations[u] = metricImplementationClass

	def run(self, onlyCheck: bool = False, quiet: bool = False) -> list:

		if self.data is None:
			raise RuntimeError("No valid input data loaded.")

		results = []

		for comp in self.data["comparisons"]:

			metricUcn = comp["metric"]["ucn"]
			metricImplementationUcn = comp["metric"]["implementation"]
			params = comp["metric"]["params"]
			reported = comp["result"]["reportedQuantification"]
			uncertainty = comp["result"]["uncertainty"]

			if metricImplementationUcn not in self.implementations:
				raise RuntimeError("Unknown metric implementation UCN: " + metricImplementationUcn)

			MetricImplementationClass = self.implementations[metricImplementationUcn]

			implementation = MetricImplementationClass()

			providedMetric = implementation.getMetricUcnForImplementation(metricImplementationUcn)

			result = Runner.Result()
			result.reported = reported
			result.uncertainty = uncertainty

			if not providedMetric == metricUcn:
				if not quiet:
					warnings.warn("Metric implementation " + metricImplementationUcn + " does not provide metric " + metricUcn + ". Skipping comparison.")
				result.value = None
			else:
				result.value = implementation.process(implementationUcn=metricImplementationUcn, rootPath=self.folder, params=params, onlyCheck=onlyCheck, quiet=quiet)


			results.append(result)


		return results

