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
		self.providers = dict()


	def load(self, filename: str):

		head, tail = os.path.split(filename)

		self.folder = head

		with open(filename) as jsonData:
			self.data = json.load(jsonData)

	def registerProvider(self, metricProviderClass):

		providerUcns = metricProviderClass.getProviderUcns()

		for u in providerUcns:
			self.providers[u] = metricProviderClass

	def run(self, onlyCheck: bool = False, quiet: bool = False) -> list:

		if self.data is None:
			raise RuntimeError("No valid input data loaded.")

		results = []

		for comp in self.data["comparisons"]:

			metricUcn = comp["metric"]["ucn"]
			metricProviderUcn = comp["metric"]["provider"]
			params = comp["metric"]["params"]
			reported = comp["result"]["reportedQuantification"]
			uncertainty = comp["result"]["uncertainty"]

			if metricProviderUcn not in self.providers:
				raise RuntimeError("Unknown metric provider UCN: " + metricProviderUcn)

			MetricProviderClass = self.providers[metricProviderUcn]

			provider = MetricProviderClass()

			providedMetric = provider.getMetricUcnForProvider(metricProviderUcn)

			result = Runner.Result()
			result.reported = reported
			result.uncertainty = uncertainty

			if not providedMetric == metricUcn:
				if not quiet:
					warnings.warn("Metric provider " + metricProviderUcn + " does not provide metric " + metricUcn + ". Skipping comparison.")
				result.value = None
			else:
				result.value = provider.process(providerUcn=metricProviderUcn, rootPath=self.folder, params=params, onlyCheck=onlyCheck, quiet=quiet)


			results.append(result)


		return results

