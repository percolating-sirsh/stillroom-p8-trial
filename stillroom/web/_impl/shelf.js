import {api, el, today, dayNumber, formatDate, illustration} from './api.js';

function batchCard(batch, index) {
  const card = el('a', 'card');
  card.href = `#batch/${encodeURIComponent(batch.id)}`;
  card.setAttribute('aria-label', `Open journal: ${batch.name}`);
  card.append(illustration(batch, String(index + 1).padStart(3, '0')), el('h3', '', batch.name));
  const meta = el('div', 'meta');
  meta.append(el('span', '', batch.notes || batch.kind), el('span', '', `Day ${Math.max(1, dayNumber(today()) - dayNumber(batch.started_on) + 1)}`));
  const foot = el('div', 'foot');
  const status = el('span', 'pill');
  status.append(el('span', 'dot'), document.createTextNode(batch.status === 'active' ? 'Quietly fermenting' : 'Finished'));
  foot.append(status, el('span', '', 'Open journal ↗'));
  card.append(meta, foot);
  return card;
}

function checkins(batches) {
  const box = document.querySelector('#checkins');
  box.replaceChildren();
  const active = batches.filter(batch => batch.status === 'active').sort((a,b) => a.next_checkin.localeCompare(b.next_checkin));
  if (!active.length) box.append(el('p', 'checkin-empty', 'A quiet shelf. Your next check-ins will appear here.'));
  active.slice(0,5).forEach(batch => {
    const days = dayNumber(batch.next_checkin) - dayNumber(today());
    const row = el('div', 'checkin');
    const link = el('a');
    link.href = `#batch/${encodeURIComponent(batch.id)}`;
    link.append(el('span', `when ${days > 0 ? 'upcoming' : ''}`, days < 0 ? 'CHECK-IN DUE' : days === 0 ? 'TODAY' : formatDate(batch.next_checkin).toUpperCase()), el('strong', '', batch.name), el('span', 'small', 'Record what you notice ↗'));
    row.append(link);
    box.append(row);
  });
  document.querySelector('#active-count').textContent = String(active.length).padStart(2,'0');
  document.querySelector('#due-count').textContent = String(active.filter(batch => batch.next_checkin <= today()).length).padStart(2,'0');
  document.querySelector('#all-count').textContent = String(batches.length);
}

function emptyState(filtered, clear, reload) {
  const empty = el('div', 'empty');
  empty.append(el('div', 'sprig', '❧'), el('h2', '', filtered ? 'Nothing on this shelf matches' : 'A little room for something good'), el('p', '', filtered ? 'Try another name or return to the whole collection.' : 'Your first jar is the beginning of a small story. Start a batch of your own, or explore a fictional sample collection.'));
  const actions = el('div', 'actions');
  if (filtered) {
    const button = el('button', 'ghost', 'Clear filters');
    button.onclick = clear;
    actions.append(button);
  } else {
    const start = el('a', 'button', 'Start a batch');
    start.href = '#new';
    const sample = el('button', 'ghost', 'Load sample collection');
    sample.onclick = async () => {
      sample.disabled = true;
      try { await api('/api/samples', {method:'POST'}); await reload(); }
      catch (error) { empty.append(el('p', 'error', error.message)); sample.disabled = false; }
    };
    actions.append(start, sample);
  }
  empty.append(actions);
  return empty;
}

function setupShelf() {
  let filter = '', sequence = 0, timer;
  const input = document.querySelector('#search');
  const grid = document.querySelector('#batches');
  const status = document.querySelector('#shelf-status');
  const buttons = [...document.querySelectorAll('[data-filter]')];
  const clear = () => { input.value = ''; filter = ''; buttons.forEach(button => {button.classList.toggle('active', !button.dataset.filter); button.setAttribute('aria-pressed', String(!button.dataset.filter));}); reload(); };
  async function reload() {
    const request = ++sequence;
    grid.setAttribute('aria-busy', 'true');
    status.textContent = 'Opening your shelf…';
    const params = new URLSearchParams({q:input.value});
    if (filter) params.set('status',filter);
    try {
      const [batches, all] = await Promise.all([api(`/api/batches?${params}`), api('/api/batches')]);
      if (request !== sequence) return;
      grid.replaceChildren(...batches.map(batchCard));
      if (!batches.length) grid.append(emptyState(Boolean(input.value || filter), clear, reload));
      status.textContent = all.some(batch => batch.sample) ? 'Sample collection included · fictional batches are labelled SAMPLE.' : `${batches.length} ${batches.length === 1 ? 'batch' : 'batches'} on this shelf · saved in your personal journal`;
      checkins(all);
    } catch (error) {
      if (request !== sequence) return;
      status.textContent = error.message;
      const retry = el('button', 'ghost', 'Try again');
      retry.onclick = reload;
      grid.replaceChildren(retry);
    } finally { if (request === sequence) grid.setAttribute('aria-busy', 'false'); }
  }
  buttons.forEach(button => { button.onclick = () => {filter = button.dataset.filter; buttons.forEach(item => {item.classList.toggle('active', item === button); item.setAttribute('aria-pressed', String(item === button));}); reload();}; });
  input.addEventListener('input', () => {clearTimeout(timer); timer = setTimeout(reload, 180);});
  window.addEventListener('shelf:refresh', reload);
  reload();
}

setupShelf();
