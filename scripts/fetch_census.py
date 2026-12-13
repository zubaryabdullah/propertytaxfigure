#!/usr/bin/env python3
"""Download county and state medians from the Census ACS 5-year API.
Needs the CENSUS_API_KEY environment variable (a GitHub Actions secret).
Writes data/census_counties.csv and data/census_states.csv with the newest year available."""
import csv, json, os, sys, urllib.request, datetime

KEY = os.environ.get('CENSUS_API_KEY', '').strip()
if not KEY:
    sys.exit('CENSUS_API_KEY is not set')
VARS = 'NAME,B25103_001E,B25077_001E,B19013_001E'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data')

def get(year, geo):
    url = f'https://api.census.gov/data/{year}/acs/acs5?get={VARS}&for={geo}&key={KEY}'
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read())

def clean(v):
    try:
        n = int(float(v))
        return '' if n < 0 else n   # negative values are Census annotation codes (no estimate)
    except (TypeError, ValueError):
        return ''

year = None
for y in range(datetime.date.today().year - 1, datetime.date.today().year - 4, -1):
    try:
        states = get(y, 'state:*'); year = y; break
    except Exception as ex:
        print(f'{y}: not available ({ex})')
if not year:
    sys.exit('No ACS 5-year release found')
counties = get(year, 'county:*')
print('ACS 5-year release', year, '-', len(states) - 1, 'states,', len(counties) - 1, 'counties')

def write(name, rows, county):
    with open(os.path.join(OUT, name), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['acs_year', 'state', 'county', 'fips', 'median_tax', 'median_value', 'median_income'])
        for r in rows[1:]:
            name_, tax, val, inc = r[0], clean(r[1]), clean(r[2]), clean(r[3])
            if county:
                cty, st = name_.rsplit(', ', 1); fips = r[4] + r[5]
            else:
                cty, st, fips = '', name_, r[4]
            w.writerow([year, st, cty, fips, tax, val, inc])

write('census_states.csv', states, False)
write('census_counties.csv', counties, True)
