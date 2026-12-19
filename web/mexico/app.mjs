import {el, choices, chart, table, exportCsv} from '../ui.mjs';
import {label, signed, period, compare} from './model.mjs';

async function load() {
  const response = await fetch('./shared.json');
  if (!response.ok) throw new Error('Missing comparison data');
  const data = await response.json();
  const months = data.rows.map(row => row[0]);
  const selected = period(months, new URLSearchParams(location.search));
  const options = months.map(key => [key, label(key)]);
  choices('from', options, selected.from);
  choices('to', options, selected.to);
  el('content').hidden = false;
  el('status').textContent = selected.fallback ? 'That period is unavailable. Showing the latest shared year.' : '';
  el('coverage').textContent = 'Shared months from ' + label(months[0]) + ' to ' + label(months.at(-1)) + '.';
  el('ca-source').textContent = 'Through ' + label(data.caThrough) + ', retrieved ' + data.caRetrieved + '.';
  el('mx-source').textContent = 'Through ' + label(data.mxThrough) + ', retrieved ' + data.mxRetrieved.slice(0, 10) + '.';
  if (data.caThrough !== data.mxThrough) {
    el('coverage').textContent += ' Canada has reported through ' + label(data.caThrough)
      + ' and Mexico through ' + label(data.mxThrough) + '.';
  }
  const check = data.check;
  if (check.status !== 'ok' || Date.now() - Date.parse(check.checkedAt) > 192 * 3600000) {
    const warning = check.status !== 'ok' ? 'The latest INEGI check failed' : 'The INEGI check is overdue';
    el('warning').textContent = warning + '. Showing the last verified Mexican edition from ' +
      data.mxRetrieved.slice(0, 10) + '. Last attempt on ' + check.checkedAt.slice(0, 10) + ' UTC.';
  }
  const headers = ['Month', 'Canada CPI', 'Mexico INPC', 'Canada from 100', 'Mexico from 100'];

  function render() {
    const from = el('from').value, to = el('to').value;
    if (from >= to) {
      el('results').hidden = true;
      el('status').textContent = 'Choose an ending month after the starting month.';
      return;
    }
    const {values, canada, mexico, gap} = compare(data.rows, from, to);
    el('results').hidden = false;
    el('window').textContent = label(from) + ' to ' + label(to);
    el('ca-rate').textContent = signed(canada) + '%';
    el('mx-rate').textContent = signed(mexico) + '%';
    el('gap').textContent = signed(gap);
    el('ca-range').textContent = 'CPI from ' + values[0][1].toFixed(1) + ' to ' + values.at(-1)[1].toFixed(1);
    el('mx-range').textContent = 'INPC from ' + values[0][2].toFixed(3) + ' to ' + values.at(-1)[2].toFixed(3);
    chart(values.map(row => row[0]), [values.map(row => row[3]), values.map(row => row[4])],
      ['Canada', 'Mexico']);
    const rows = values.map(([key, ca, mx, a, b]) => [key, ca.toFixed(1), mx.toFixed(3), a.toFixed(2), b.toFixed(2)]);
    table('history', headers, rows);
    el('download').onclick = () => exportCsv([...headers, 'Statistics Canada table 18-10-0004-01 retrieved',
      'Fuente: INEGI, INPC 910392 retrieved', 'Rebasing by CoolCode'],
      values.map(row => [...row, data.caRetrieved, data.mxRetrieved.slice(0, 10), from + ' = 100']),
      'canada-mexico-inflation-' + from + '-' + to);
    el('share').href = '?from=' + from + '&to=' + to;
  }
  function change() {
    el('status').textContent = '';
    render();
  }
  for (const key of ['from', 'to']) el(key).addEventListener('change', change);
  for (const button of document.querySelectorAll('[data-years]')) {
    button.addEventListener('click', () => {
      const years = Number(button.dataset.years);
      el('from').value = years ? months.at(-12 * years - 1) : months[0];
      el('to').value = months.at(-1);
      change();
    });
  }
  render();
}

load().catch(() => {
  el('content').hidden = true;
  el('status').textContent = 'Could not load the two national series. Reload or open the official sources below.';
});
