import math
from abc import ABC, abstractmethod
import dataclasses
import numpy as np
from enum import Enum


class ISource(ABC):
	"""
	Abstract base class for data sources
	"""

	@abstractmethod
	def getPossibleOutputDimensions(self):
		"""
		Returns a list of possible output dimensions, or math.inf, if arbitrary dimensions can arise at a given index
		"""
		pass

	@abstractmethod
	def convertToNDArray(self) -> np.ndarray:
		"""
		Convert a data source to a given numpy.ndarray
		:return:
		"""
		pass


class IMetric(ABC):
	"""
	Abstract base class for metrics
	"""

	class Principle(Enum):
		kZERO_IS_BEST = 0
		kLOWER_IS_BETTER = 1
		kHIGHER_IS_BETTER = 2

	@abstractmethod
	def compare(self, a: np.ndarray, b: np.ndarray) -> float:
		pass

	def getPrinciple(self) -> Principle:
		pass


# Specific definitions

@dataclasses.dataclass
class SourceExistingRGBImageDataset(ISource):
	"""
	Data source for existing set of RGB images
	"""
	name: str
	url: str
	md5Hash: str
	fileGlob: str

	def getPossibleOutputDimensions(self):
		return [math.inf, math.inf, 3, math.inf, math.inf]

	def convertToNDArray(self):
		# Locate / download the dataset
		# Calculate the hash
		# Unzip to anywhere
		# use the fileGlob regex inside the unzipped folder
		# to calculate an np.ndarray of size numImages x numChannels=3 x imageWidth x imageHeight
		pass


@dataclasses.dataclass
class SourceExisting2DTrajectory(ISource):
	"""
	Data source for existing 2D trajectory
	"""
	name: str
	xValues: list
	yValues: list

	def getPossibleOutputDimensions(self):
		return [2, math.inf]

	def convertToNDArray(self):
		return np.array([self.xValues, self.yValues])


class EndpointComparisonMetric(IMetric):
	"""
	Checks distance between two trajectory endpoints
	"""

	def compare(self, a: np.ndarray, b: np.ndarray):
		return np.linalg.norm(a[0, -1] - b[0, -1])

	def getPrinciple(self) -> IMetric.Principle:
		return IMetric.Principle.kLOWER_IS_BETTER


class QSQRunner:
	"""
	Main QSQ runner class
	"""
	def __init__(self, sourceSimulation: ISource, sourceReference: ISource, metric: IMetric, expectedResult: float | None = None, expectedMargin : float = 0.0):
		"""
		Initialize the runner with the three main components
		:param sourceSimulation: The source for the simulation data
		:param sourceReference: The source for the reference data
		:param metric: The comparison metric
		:param expectedResult: (Optional) The expected result of this metric
		:param expectedMargin: (Optional) The expected margin within which a result may lie
		"""
		self.sourceSimulation = sourceSimulation
		self.sourceReference = sourceReference
		self.metric = metric
		self.result = None
		self.expectedResult = expectedResult
		self.expectedMargin = expectedMargin

	def run(self):
		"""
		Run the comparison
		:return: The metric value
		"""
		arrayRef = self.sourceReference.convertToNDArray()
		arraySim = self.sourceSimulation.convertToNDArray()

		self.result = self.metric.compare(arrayRef, arraySim)

		return self.result

	def print(self):
		"""
		Print the metric value
		"""
		print("Measured:", self.result)

		if self.expectedResult is not None:
			difference = self.result-self.expectedResult
			print("Expected: ", self.expectedResult)
			print("Difference:", difference)
			print("Allowed difference:", self.expectedMargin)

			if difference <= self.expectedMargin:
				print("PASSED")
			else:
				print("FAILED")



if __name__ == "__main__":

	# The idea is that the following would be printed on the
	# Carla simulation product packaging:
	# "Carla achieves an error below three meters between simulated
	# braking distance and the FamousTrajectoryBenchmark, see QSQ parameters below"

	simSource = SourceExisting2DTrajectory(name="MyCarlaTestDrive", xValues=[0.0, 1.0, 2.0, 4.0, 5.0], yValues=[0, 0, 0, 0, 0])
	refSource = SourceExisting2DTrajectory(name="FamousTrajectoryBenchmark", xValues=[0.0, 0.5, 1.0, 1.5, 2.0], yValues=[0, 0, 0, 0, 0])

	metric = EndpointComparisonMetric()

	qsq = QSQRunner(simSource, refSource, metric, expectedResult=0.0, expectedMargin=3.0)

	qsq.run()

	qsq.print()
