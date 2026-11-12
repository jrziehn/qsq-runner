import argparse

import qsq
import qsq.gencsv.rmse


def parse_args():
	parser = argparse.ArgumentParser(
		prog='qsqunner',
		description='Runs QSQ JSON file.',
		epilog='(C) Fraunhofer IOSB')

	parser.add_argument("-i", "--input", type=str, help="input QSQ Json", required=True)
	parser.add_argument('-c', '--check', action='store_false')
	parser.add_argument('-q', '--quiet', action='store_true')

	return parser.parse_args()


def main():
	args = parse_args()

	runner = qsq.Runner()

	runner.load(args.input)

	result = runner.run()

	print("Metric result = " + str(result.value))
	print("Reported = " + str(result.reported) + " +/- " + str(result.uncertainty))

	if abs(result.value - result.reported) <= result.uncertainty:
		status = "PASS"
	else:
		status = "FAIL"

	print("Status = " + status)


if __name__ == '__main__':
	main()
