import abc


@abc.abstractmethod
class IMetricProvider:
	def process(self, rootPath: str, onlyCheck: bool) -> None:
		pass
