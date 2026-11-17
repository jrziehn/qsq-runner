import argparse

import qsq
from qsq.gencsv import GenericCSVMetricImplementation


def parse_args():
	parser = argparse.ArgumentParser(
		prog='qsqrunner',
		description='Runs QSQ JSON file.',
		epilog='(C) Fraunhofer IOSB')

	parser.add_argument("-i", "--input", type=str, help="input QSQ Json", required=True)
	parser.add_argument('-c', '--check', action='store_true', default=False)
	parser.add_argument('-q', '--quiet', action='store_true')

	return parser.parse_args()


def main():
	import qsq.gencsv.rmse
	#import qsq.gencsv.absolute_difference

	args = parse_args()

	runner = qsq.Runner()

	runner.registerImplementation(metricImplementationClass=GenericCSVMetricImplementation)

	runner.load(args.input)

	results = runner.run(onlyCheck=args.check, quiet=args.quiet)

	if args.check:
		print("Check completed.")
		return


	for i, result in enumerate(results):

		print("==== Comparison " + str(i) + " ====")

		if result.value is None:
			print("No result computed. Check log for details.")
		else:

			print("Metric result = " + str(result.value))
			print("Reported = " + str(result.reported) + " +/- " + str(result.uncertainty))

			if abs(result.value - result.reported) <= result.uncertainty:
				status = "PASS"
			else:
				status = "FAIL"

			print("Status = " + status)

		print("\n")


if __name__ == '__main__':
	main()
