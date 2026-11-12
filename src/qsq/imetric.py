import abc


class IMetricProvider(abc.ABC):
	@abc.abstractmethod
	def process(self, providerUcn : str, rootPath: str, params: dict, onlyCheck: bool, quiet: bool) -> float|None:
		"""
		Calculate the applicable metric(s) on the input data
		:param providerUcn: The UCN of the metric provider that shall be computed.
		:param rootPath: The root path of the QSQ project
		:param params: The JSON dictionary of parameters.
		:param onlyCheck: Do not calculate metric, only check validity of input data
		:param quiet: Do not emit warnings and messages, only raise exceptions if necessary
		:return: The metric value, or None if onlyCheck is True
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getMetricUcns(cls) -> list:
		"""
		Provide a list of all metric UCNs that this metric provider offers
		:return: List of all metric UCNs
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getProviderUcns(cls) -> list:
		"""
		Provide a list of all metric provider UCNs that this metric provider offers
		:return: List of all metric provider UCNs
		"""
		pass

	@classmethod
	@abc.abstractmethod
	def getMetricUcnForProvider(cls, providerUcn : str) -> str|None:
		"""
		Provide the metric UCN that a provider with a given UCN offers
		:param providerUcn: The UCN of the provider
		:return: The UCN of the corresponding metric or None if provider not found
		"""
		pass