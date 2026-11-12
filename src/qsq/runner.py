import dataclasses
import json
import os

from .gencsv import GenericCSVMetricProvider


class Runner:
	@dataclasses.dataclass
	class Result:
		value: float | None = None
		reported: float | None = None
		uncertainty: float | None = None

	def __init__(self):
		self.data = None
		self.folder = None

	def load(self, filename: str):

		head, tail = os.path.split(filename)

		self.folder = head

		with open(filename) as jsonData:
			self.data = json.load(jsonData)

	def run(self, onlyCheck: bool = False) -> Result:

		if self.data is not None:
			if self.data["comparisons"][0]["metric"]["ucn"] == "asam.net/qsq/metric/RMSE/PairedCSV":
				params = self.data["comparisons"][0]["metric"]["params"]
				reported = self.data["comparisons"][0]["result"]["reportedQuantification"]
				uncertainty = self.data["comparisons"][0]["result"]["uncertainty"]
				csvC = GenericCSVMetricProvider(params)

				result = Runner.Result()

				result.value = csvC.process(self.folder, onlyCheck=onlyCheck)
				result.reported = reported
				result.uncertainty = uncertainty

				return result
