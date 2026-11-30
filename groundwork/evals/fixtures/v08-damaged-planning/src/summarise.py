import csv
import sys


def monthly_totals(path):
    totals = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            month = row["timestamp"][:7]
            totals[month] = totals.get(month, 0.0) + float(row["kwh"])
    return totals


if __name__ == "__main__":
    for month, kwh in sorted(monthly_totals(sys.argv[1]).items()):
        print(month, round(kwh, 1))
