import argparse
import importlib.metadata
import json
from pathlib import Path

import qsqrunner
from qsqrunner.gencsv import GenericCSVMetricImplementation


def parse_args():
	parser = argparse.ArgumentParser(
		prog='qsqrunner',
		description='Runs a QSQ JSON file.',
		epilog='(C) Fraunhofer IOSB')

	try:
		versionString = importlib.metadata.version("qsqrunner")
	except importlib.metadata.PackageNotFoundError:
		versionString = "(unknown)"

	parser.add_argument("-i", "--input", type=str, help="Input QSQ JSON.", required=True)
	parser.add_argument('-v', '--verify', help="Verify reported claims in input QSQ.", action='store_true', default=False)
	parser.add_argument('-V', '--version', action='version', version="qsqrunner version: " + versionString)
	parser.add_argument('-p', '--prepare', help="Prepare initial report, including folder hashes.", action='store_true', default=False)
	parser.add_argument('-q', '--quiet', help="Mute console warnings and errors.", action='store_true', default=False)
	parser.add_argument('-r', '--report', help="Output report of input file (or live runner results on the input file) to console.", action='store_true', default=False)
	parser.add_argument("-o", "--output", type=str, help="Output QSQ JSON", required=False)
	parser.add_argument('-nh', '--nohash', help="Skips the calculation of hashes on input folders.", action='store_true', default=False)

	return parser.parse_args()


def main():
	args = parse_args()

	if args.output is not None and Path(args.input).resolve() == Path(args.output).resolve():
		print("ERROR: Input and output file must never be the same.")
		return

	if args.verify and args.prepare:
		print("ERROR: Cannot 'verify' during a 'prepare' run.")
		return

	if (args.verify or args.prepare) and not args.report and not args.output:
		print("ERROR: A 'verify' or 'prepare' run without either 'report' or 'output' produces no visible result.")
		return

	runner = qsqrunner.Runner(verbose=not args.quiet)

	runner.registerImplementation(metricImplementationClass=GenericCSVMetricImplementation)

	runner.load(args.input)
	runner.run(verify=args.verify, report=args.report, prepare=args.prepare, calculateHashes=not args.nohash)


	if args.output is not None:
		jsonStr = json.dumps(runner.data, indent=4)
		with open(args.output, "w") as f:
			f.write(jsonStr)

if __name__ == '__main__':
	main()
