"""Rebuild the dashboard table from UCI. Pass an existing ZIP to work offline."""
from pathlib import Path
from io import BytesIO
from urllib.request import urlopen
from zipfile import ZipFile
import sys
import pandas as pd

URL = 'https://archive.ics.uci.edu/static/public/381/beijing+pm2+5+data.zip'
records = 43824
months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']

def transform(z):
    df = pd.read_csv(z.open('PRSA_data_2010.1.1-2014.12.31.csv'))
    keys = ['Year','Month','Hour','Wind','Season']
    count = 'Slots'
    x = df['pm2.5']
    # A missing reading contributes to coverage but never to the concentration denominator.
    data = pd.DataFrame({
        'Year':df.year.astype(str),'Month':df.month.map(dict(enumerate(months,1))),
        'Hour':df.hour.map(lambda n:f'{n:02}:00'),
        'Wind':df.cbwd.map({'cv':'Variable','NE':'Northeast','NW':'Northwest','SE':'Southeast'}),
        'Season':df.month.map(lambda m:['Winter','Spring','Summer','Autumn'][m%12//3]),
        'Slots':1,'Readings':x.notna().astype(int),'Particles':x.fillna(0).astype(int),
        'High':x.ge(150).astype(int),'Missing':x.isna().astype(int)
    })
    assert len(df) == records, 'Unexpected source size. Check the UCI version.'
    assert data.notna().all().all(), 'Review missing or unmatched categories.'
    grouped = data.groupby(keys, observed=True, as_index=False, sort=True).sum()
    assert grouped[count].sum() == len(data)
    return grouped.round(6)

if __name__ == '__main__':
    src = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else urlopen(URL, timeout=120).read()
    with ZipFile(BytesIO(src)) as archive:
        out = transform(archive)
    out.to_csv(Path(__file__).parent / 'data.csv', index=False, lineterminator='\n')
    print(f'Wrote {len(out):,} groups')
