import argparse
import json
import qsq
from qsq.gencsv import GenericCSVMetricImplementation


def parse_args():
	parser = argparse.ArgumentParser(
		prog='qsqrunner',
		description='Runs QSQ JSON file.',
		epilog='(C) Fraunhofer IOSB')

	parser.add_argument("-i", "--input", type=str, help="input QSQ JSON", required=True)
	parser.add_argument('-c', '--check', action='store_true', default=False)
	parser.add_argument('-v', '--verbose', action='store_true')
	parser.add_argument("-o", "--output", type=str, help="output QSQ JSON", required=False)

	return parser.parse_args()


def main():
	import qsq.gencsv.rmse

	args = parse_args()

	if args.input == args.output:
		print("ERROR: Input and output file must never be the same.")
		return

	runner = qsq.Runner(verbose=args.verbose)

	runner.registerImplementation(metricImplementationClass=GenericCSVMetricImplementation)

	runner.load(args.input)

	runner.run(compute=not args.check, report=False)

	if not args.check:
		runner.run(compute=False, report=True)

	if args.output is not None:
		jsonStr = json.dumps(runner.data, indent=4)
		with open(args.output, "w") as f:
			f.write(jsonStr)

	if args.check:
		print("Check completed.")
		return


if __name__ == '__main__':
	main()
