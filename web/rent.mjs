import {el, node, chart, table, exportCsv} from './ui.mjs';

const monthFormat = new Intl.DateTimeFormat('en-CA', {
  year: 'numeric', month: 'long', timeZone: 'UTC',
});
const monthName = month => monthFormat.format(new Date(month + '-01T00:00:00Z'));
const percent = new Intl.NumberFormat('en-CA', {
  style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1, signDisplay: 'exceptZero',
});

export function change(values, from, to) {
  return values[from] > 0 && values[to] > 0 ? values[to] / values[from] - 1 : null;
}

export function officialURL(coordinate, from, to) {
  const [place, product] = coordinate.split('.');
  const url = new URL('https://www150.statcan.gc.ca/t1/tbl1/en/cv!recreate.action');
  url.search = new URLSearchParams({
    pid:'1810000401', selectedNodeIds:'1D' + place + ',2D' + product,
    dimensionLayouts:'layout2,layout3,layout2',
    refPeriods:[from, to].map(m => m.replace('-', '') + '01').join(','),
    vectorDisplay:'true',
  });
  return url.href;
}

export function startRent(series, metadata) {
  const start = el('rent-from'), end = el('rent-to');
  const first = el('rent-a'), second = el('rent-b');
  const results = el('rent-results'), visual = el('rent-visual');
  const cards = [...results.querySelectorAll('[data-vector]')];
  const params = new URLSearchParams(location.search);
  const entries = Object.entries(metadata);
  const label = id => metadata[id].slice(0, 2).join(' · ');
  const months = [...new Set(Object.values(series).flatMap(values => Object.keys(values)))].sort();
  for (const [i, select] of [first, second].entries()) {
    for (const product of new Set(entries.map(([, row]) => row[1]))) {
      const group = node('optgroup');
      group.label = product === 'Rent' ? 'Rent alone · Canada and provinces' : 'Rented accommodation · includes cities';
      for (const [id, row] of entries) if (row[1] === product) group.append(new Option(label(id), id));
      select.append(group);
    }
    const preset = params.get(i ? 'rentB' : 'rentA');
    select.value = Object.hasOwn(metadata, preset) ? preset : cards[i].dataset.vector;
  }
  for (const [input, key] of [[start, 'rentFrom'], [end, 'rentTo']]) {
    if (params.has(key)) input.value = params.get(key);
  }

  function rank(product, from, to) {
    const rows = entries.filter(([, row]) => row[1] === product)
      .map(([id, [place]]) => ({id, place, rate:change(series[id], from, to)}))
      .sort((a, b) => (b.rate ?? -Infinity) - (a.rate ?? -Infinity));
    const scale = Math.max(.000001, ...rows.map(row => Math.abs(row.rate)));
    el('rent-rank-title').textContent = product + ' across ' + rows.length + ' places · ' + from + ' to ' + to;
    el('rent-rank').replaceChildren(...rows.map(({id, place, rate}) => {
      const li = node('li'), button = node('button'), bar = node('span', '', rate < 0 ? 'bar decrease' : 'bar');
      bar.style.width = (Math.abs(rate) / scale * 100) + '%';
      button.type = 'button';
      button.disabled = rate == null;
      button.setAttribute('aria-pressed', String(second.value === id));
      button.append(node('span', place), bar, node('strong', rate == null ? 'Unavailable' : percent.format(rate)));
      button.onclick = () => {
        second.value = id;
        update();
        second.focus();
        second.scrollIntoView({block:'center'});
      };
      li.append(button);
      return li;
    }));
  }

  function update() {
    const from = start.value, to = end.value;
    const valid = [start, end].every(input => input.validity.valid && months.includes(input.value)) && from <= to;
    results.hidden = visual.hidden = !valid;
    const ids = [first.value, second.value];
    const same = metadata[ids[0]][1] === metadata[ids[1]][1];
    const message = el('rent-status');
    if (!valid) {
      message.textContent = 'Choose months from ' + start.min + ' through ' + end.max + ' in chronological order.';
      return;
    }
    const rates = ids.map(id => change(series[id], from, to));
    const warnings = [];
    if (!same) warnings.push('These measures differ. Rent alone excludes the additional tenant costs in rented accommodation.');
    if (rates.includes(null)) warnings.push('A selected place has no index for one of these months. Try Full shared history.');
    message.textContent = warnings.join(' ');
    cards.forEach((card, i) => {
      const id = ids[i], values = series[id];
      card.dataset.vector = id;
      card.querySelector('h3').textContent = label(id);
      card.querySelector('.big').textContent = rates[i] == null ? 'Unavailable' : percent.format(rates[i]);
      const observation = month => (values[month] == null ? 'Unavailable' : values[month].toFixed(1)) + ' in ' + monthName(month);
      card.querySelector('.rent-indexes').textContent = observation(from) + ' · ' + observation(to) +
        '. Series begins ' + monthName(metadata[id][2]) + '.';
      const link = card.querySelector('a');
      link.href = officialURL(metadata[id][3], from, to);
      link.textContent = 'Statistics Canada · ' + id;
    });
    const gap = (rates[0] - rates[1]) * 100;
    el('rent-gap').textContent = !same || rates.includes(null) ? '' : Math.abs(gap) < .05
      ? 'The two changes match to within 0.05 percentage points.'
      : 'The percentage change in ' + metadata[ids[gap > 0 ? 0 : 1]][0] + ' was ' + Math.abs(gap).toFixed(1) + ' percentage points higher.';
    const link = new URL('./', location.href);
    link.search = new URLSearchParams({rentA:ids[0], rentB:ids[1], rentFrom:from, rentTo:to});
    link.hash = 'rental-inflation';
    el('rent-share').href = link.href;
    const dates = months.filter(m => m >= from && m <= to);
    const lines = ids.map(id => dates.map(m => {
      const rate = change(series[id], from, m);
      return rate == null ? null : (1 + rate) * 100;
    }));
    chart(dates, lines, ids.map(label), 'rent-');
    const headings = ['Month', ...ids.map(label), ...ids.map(id => label(id) + ' (start = 100)')];
    const rows = dates.map((m, i) => [m, ...ids.map(id => series[id][m] ?? ''), ...lines.map(line => line[i]?.toFixed(2) ?? '')]);
    table('rent-table', headings, rows.map(row => row.map(value => value === '' ? '—' : value)));
    el('rent-download').onclick = () => exportCsv(headings, rows, 'rental-cpi-' + from + '-' + to);
    rank(metadata[first.value][1], from, to);
  }

  el('rent-controls').hidden = false;
  for (const input of [first, second, start, end]) input.addEventListener('input', update);
  for (const button of document.querySelectorAll('#rent-controls [data-pair]')) {
    button.onclick = () => {
      [first.value, second.value] = button.dataset.pair.split(',');
      update();
    };
  }
  for (const button of document.querySelectorAll('#rent-controls [data-years]')) {
    button.onclick = () => {
      end.value = end.max;
      start.value = (Number(end.max.slice(0, 4)) - Number(button.dataset.years)) + end.max.slice(4);
      update();
    };
  }
  el('rent-common').onclick = () => {
    const dates = months.filter(m => series[first.value][m] && series[second.value][m]);
    start.value = dates[0];
    end.value = dates.at(-1);
    update();
  };
  update();
}
