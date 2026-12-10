import csv
import datetime

with open("testfile.csv", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    print(reader.fieldnames)
    for row in reader:
        print(repr(reader.fieldnames))


        

