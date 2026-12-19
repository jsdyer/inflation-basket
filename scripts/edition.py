"""Reconcile the three calculators against the periods in the two source archives."""
from datetime import date
import math

from cpi_coverage import ALL_ITEMS, BASKETS, RENTALS
from history import validate_history
from rent import validate as validate_rent

CATEGORIES = ('Food', 'Shelter', 'Household operations, furnishings and equipment',
              'Clothing and footwear', 'Transportation', 'Health and personal care',
              'Recreation, education and reading',
              'Alcoholic beverages, tobacco products and recreational cannabis', 'All-items')


def months_between(first, last):
    def ordinal(ym):
        d = date.fromisoformat(ym + '-01')
        return 12 * d.year + d.month - 1
    return [f'{i // 12:04d}-{i % 12 + 1:02d}' for i in range(ordinal(first), ordinal(last) + 1)]


def validate_edition(data, dollars, status):
    """Reject mixed, truncated or internally inconsistent releases before deploying."""
    end = status['source_periods']['18100004']
    year = status['source_periods']['18100007']
    months = months_between('2002-01', end)
    if (not months or data['months'] != months or status['start'] != months[0]
            or status['end'] != end or status['count'] != len(months) * len(BASKETS) * len(CATEGORIES)):
        raise ValueError('Monthly basket coverage differs from Statistics Canada metadata')
    if (tuple(data['regions']) != tuple(BASKETS) or tuple(data['categories']) != CATEGORIES
            or set(data['series']) != set(BASKETS) or set(data['weights']) != set(BASKETS)
            or set(data['rent']) != set(RENTALS)
            or {k: tuple(v) for k, v in data['rentSeries'].items()} != RENTALS
            or status['basket_places'] != len(BASKETS) or status['rental_series'] != len(RENTALS)
            or status['dollar_places'] != len(ALL_ITEMS)):
        raise ValueError('Series inventory or source labels changed')
    validate_history(dollars)
    for g, (start, _, _) in ALL_ITEMS.items():
        first_year = int(start[:4]) + (start[5:] != '01')
        last_year = int(end[:4]) - (end[5:] != '12')
        if (dollars['latest_month'][g]['date'] != end
                or sorted(dollars['annual'][g]) != [str(y) for y in range(first_year, last_year + 1)]):
            raise ValueError(f'Historical CPI coverage mismatch for {g}')
    validate_rent(data['rent'], end)
    for vector, values in data['rent'].items():
        if sorted(values) != months_between(RENTALS[vector][2], end):
            raise ValueError(f'Gap in rental index {vector}')
    for g in BASKETS:
        series = data['series'][g]
        if (sorted(series) != months or any(len(row) != len(CATEGORIES)
                or not all(v is not None and math.isfinite(v) and v > 0 for v in row)
                for row in series.values())):
            raise ValueError(f'Gap in spending basket for {g}')
        if series[end][-1] != dollars['latest_month'][g]['index']:
            raise ValueError(f'Latest all-items CPI disagrees between calculators for {g}')
        weights = data['weights'][g]
        values = weights['values']
        if (weights['year'] != year or len(values) != 8 or
                not all(v is not None and math.isfinite(v) and v >= 0 for v in values) or abs(sum(values) - 100) >= 0.15):
            raise ValueError(f'Check published weight coverage for {g}')
