"""Extract eight major CPI components and corresponding published basket weights."""
from source import ROOT, rows, publish
import json
from edition import CATEGORIES, validate_edition
from rent import SERIES as RENT_SERIES, collect as collect_rent
from history import add_observation,build_history,publish_history

from cpi_coverage import BASKETS as REGIONS, ALL_ITEMS


def read_table(code, periods):
    stream = rows(code, periods=periods)
    head = next(stream)
    if len(head) != len(set(head)):
        raise ValueError(f'Duplicate header in {code}')
    for row in stream:
        if len(row) != len(head):
            raise ValueError(f'Unexpected row width in {code}')
        yield dict(zip(head, row))


def main():
    periods = {}
    series={g:{} for g in REGIONS}
    rent={vector:{} for vector in RENT_SERIES}
    count=0
    historical={g:{} for g in ALL_ITEMS}
    for r in read_table('18100004', periods):
        add_observation(historical,r)
        collect_rent(rent,r)
        g=r['GEO']; cat=r['Products and product groups']; date=r['REF_DATE']
        if g not in series or cat not in CATEGORIES or date < '2002-01' or not r['VALUE']: continue
        if r['UOM']!='2002=100' or r['SCALAR_FACTOR']!='units':raise ValueError('Unexpected CPI base')
        vals=series[g].setdefault(date,[None]*len(CATEGORIES)); pos=CATEGORIES.index(cat)
        if vals[pos] is not None:raise ValueError('Duplicate component per region and month')
        vals[pos]=float(r['VALUE']);count+=1
    weights={g:{} for g in REGIONS}
    for r in read_table('18100007', periods):
        g=r['GEO']; cat=r['Products and product groups']
        if (g not in weights or cat not in CATEGORIES[:-1] or not r['VALUE']
            or r['Price period of weight']!='Weight at basket reference period prices'
            or r['Geographic distribution of weight']!='Distribution to selected geographies'):continue
        values = weights[g].setdefault(r['REF_DATE'], [None] * 8)
        pos = CATEGORIES.index(cat)
        if values[pos] is not None or (r['UOM'], r['SCALAR_FACTOR']) != ('Percent', 'units'):
            raise ValueError(f'Duplicate or unexpected basket weight for {g}')
        values[pos] = float(r['VALUE'])
    year = periods['18100007']
    current = {g: {'year': year, 'values': weights[g][year]} for g in REGIONS}
    months = sorted(series['Canada'])
    dollars = build_history(historical)
    data = dict(regions=REGIONS, categories=CATEGORIES, months=months, series=series,
                weights=current, rent=rent, rentSeries=RENT_SERIES)
    status = dict(start=months[0], end=months[-1], count=count, basket_places=len(REGIONS),
                  rental_series=len(rent), dollar_places=len(historical), source_periods=periods)
    validate_edition(data, dollars, status)
    saved = ROOT / 'web/data/status.json'
    if saved.exists():
        previous = json.loads(saved.read_text())
        if (status['end'] < previous['end'] or
                year < previous.get('source_periods', {}).get('18100007', '')):
            raise ValueError('Source archive is older than the saved edition')
    publish(data, status)
    publish_history(dollars)


if __name__ == '__main__':
    main()
