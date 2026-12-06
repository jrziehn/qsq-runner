import abc
from typing import Callable


class IMetricImplementation(abc.ABC):

	@abc.abstractmethod
	def setMessageFunctions(self, funWarn: Callable[[str], None], funErr: Callable[[str], None]):
		"""Set a callable functions on which warnings and errors are emitted.

		Whether the message is actually displayed, logged or ignored is handled by the runner."""
		pass

	@abc.abstractmethod
	def process(self, implementationUcn: str, rootPath: str, referencePath: str, simulationPath: str, params: dict, onlyCheck: bool, funWarn: Callable[[str], None], funErr: Callable[[str], None]) -> float | None:
		"""
		Calculate the applicable metric(s) on the input data
		:param simulationPath: Path to the simulation data, relative to the root path
		:param referencePath: Path to the reference data, relative to the root path
		:param implementationUcn: The UCN of the metric implementation that shall be computed.
		:param rootPath: The root path of the QSQ project
		:param params: The JSON dictionary of parameters.
		:param onlyCheck: Do not calculate metric, only check validity of input data
		:param funErr: Function for emitting errors
		:param funWarn: Function for emitting warnings
		:return: The metric value, or None if onlyCheck is True
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getMetricUcns(cls) -> list:
		"""
		Provide a list of all metric UCNs that this metric implementation offers
		:return: List of all metric UCNs
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getImplementationUcns(cls) -> list:
		"""
		Provide a list of all metric implementation UCNs that this metric implementation offers
		:return: List of all metric implementation UCNs
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getMetricUcnForImplementation(cls, implementationUcn: str) -> str | None:
		"""
		Provide the metric UCN that a implementation with a given UCN offers
		:param implementationUcn: The UCN of the implementation
		:return: The UCN of the corresponding metric or None if implementation not found
		"""
		pass
