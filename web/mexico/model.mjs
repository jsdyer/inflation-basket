// Work in each country's own national index. Only changes share a unit.
const month = new Intl.DateTimeFormat('en-CA', { month: 'long', year: 'numeric', timeZone: 'UTC' });
export const label = key => month.format(new Date(key + '-01T00:00:00Z'));
export const signed = value => new Intl.NumberFormat('en-CA', {
  minimumFractionDigits: 2, maximumFractionDigits: 2, signDisplay: 'exceptZero'
}).format(value);

export function period(months, search) {
  const from = search.get('from'), to = search.get('to');
  if (months.includes(from) && months.includes(to) && from < to) return {from, to};
  return {from: months.at(-13), to: months.at(-1), fallback: from !== null || to !== null};
}

export function compare(rows, from, to) {
  const window = rows.filter(([date]) => date >= from && date <= to);
  if (from >= to || window[0]?.[0] !== from || window.at(-1)?.[0] !== to)
    throw new RangeError('Choose an ending month after the starting month.');
  const [, caStart, mxStart] = window[0];
  const values = window.map(([date, ca, mx]) => {
    if (![ca, mx].every(value => Number.isFinite(value) && value > 0))
      throw new RangeError('A monthly index is unavailable.');
    return [date, ca, mx, 100 * (ca / caStart), 100 * (mx / mxStart)];
  });
  const [, , , caEnd, mxEnd] = values.at(-1);
  return {values, canada: caEnd - 100, mexico: mxEnd - 100, gap: mxEnd - caEnd};
}
