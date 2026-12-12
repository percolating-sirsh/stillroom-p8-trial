import {api, el, today, formatDate, illustration} from './api.js';

function message(id, text) {
  const node = document.querySelector(id);
  node.textContent = text;
  node.hidden = !text;
}

function notice(text) { message('#notice', text); }
function refresh() { window.dispatchEvent(new Event('shelf:refresh')); }
function busy(form, value) { form.querySelectorAll('button').forEach(button => { button.disabled = value; }); }

function seedDates() {
  const start = document.querySelector('#new-started');
  const checkin = document.querySelector('#new-checkin');
  start.value = today();
  start.max = today();
  const later = new Date(`${today()}T12:00:00`);
  later.setDate(later.getDate() + 2);
  checkin.value = [later.getFullYear(), String(later.getMonth()+1).padStart(2,'0'), String(later.getDate()).padStart(2,'0')].join('-');
  checkin.min = start.value;
}

function setupCreation() {
  const form = document.querySelector('#batch-form');
  let operation = crypto.randomUUID();
  seedDates();
  document.querySelector('#new-started').addEventListener('change', event => {document.querySelector('#new-checkin').min = event.target.value;});
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    busy(form, true);
    message('#batch-error', '');
    const data = Object.fromEntries(new FormData(form));
    try {
      const batch = await api('/api/batches', {method:'POST', body:JSON.stringify({id:operation, ...data})});
      form.reset();
      operation = crypto.randomUUID();
      seedDates();
      refresh();
      location.hash = `batch/${encodeURIComponent(batch.id)}`;
      notice('Your batch has a place on the shelf.');
    } catch (error) { message('#batch-error', error.message); }
    finally { busy(form, false); }
  });
}

function showEntries(batch) {
  const box = document.querySelector('#observations');
  box.replaceChildren();
  if (!batch.observations.length) box.append(el('p', 'intro', 'The first page is yours. Record something you notice to begin this journal.'));
  [...batch.observations].reverse().forEach(entry => {
    const article = el('article', 'entry');
    article.append(el('span', 'eyebrow', `${formatDate(entry.recorded_on)} · OBSERVATION`), el('p', '', entry.text));
    box.append(article);
  });
}

function paintBatch(batch, draft) {
  document.querySelector('#batch-name').textContent = batch.name;
  document.querySelector('#batch-meta').textContent = `${batch.kind} · Started ${formatDate(batch.started_on)}${batch.notes ? ` · ${batch.notes}` : ''}`;
  document.querySelector('#batch-status').textContent = batch.status === 'active' ? 'Quietly fermenting' : 'Finished';
  document.querySelector('#journal-eyebrow').textContent = batch.sample ? 'The journal / Fictional sample batch' : 'The journal / Your batch';
  document.querySelector('#journal-art').replaceChildren(illustration(batch));
  document.querySelector('#checkin-date').value = batch.next_checkin;
  document.querySelector('#checkin-date').min = batch.started_on;
  document.querySelector('#observation-text').value = draft.text;
  document.querySelector('#observation-form').hidden = batch.status === 'finished';
  document.querySelector('#finished-note').hidden = batch.status !== 'finished';
  document.querySelector('#toggle-status').textContent = batch.status === 'active' ? 'Mark finished' : 'Reopen batch';
  document.querySelector('#journal-content').hidden = false;
  showEntries(batch);
}

function setupJournal() {
  const drafts = new Map();
  let batch = null, sequence = 0;
  const noteForm = document.querySelector('#observation-form');
  const schedule = document.querySelector('#schedule-form');
  const text = document.querySelector('#observation-text');
  const getDraft = id => {if (!drafts.has(id)) drafts.set(id,{id:crypto.randomUUID(),text:''}); return drafts.get(id);};
  async function load(id) {
    const request = ++sequence;
    message('#journal-error', '');
    document.querySelector('#reload-journal').hidden = true;
    try {
      const value = await api(`/api/batches/${encodeURIComponent(id)}`);
      if (request !== sequence) return;
      batch = value;
      paintBatch(value, getDraft(id));
    } catch (error) {
      if (request !== sequence) return;
      message('#journal-error', error.message);
      document.querySelector('#reload-journal').hidden = false;
    }
  }
  text.addEventListener('input', () => {if(batch) getDraft(batch.id).text = text.value;});
  noteForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (!batch || !noteForm.reportValidity()) return;
    const selected = batch.id, draft = getDraft(selected);
    busy(noteForm, true); message('#observation-error', '');
    try {
      const saved = await api(`/api/batches/${encodeURIComponent(selected)}/observations`, {method:'POST', body:JSON.stringify({id:draft.id,text:draft.text})});
      drafts.set(selected,{id:crypto.randomUUID(),text:''});
      if (batch?.id === selected) {batch = saved; paintBatch(saved, getDraft(selected));}
      notice('Observation saved. A little change, remembered.'); refresh();
    } catch (error) { message('#observation-error', error.message); }
    finally { busy(noteForm, false); }
  });
  setupRevision(schedule, () => batch, saved => {batch = saved; paintBatch(saved,getDraft(saved.id));});
  setupNavigation(load);
}

function setupRevision(form, current, changed) {
  async function save(status) {
    const batch = current();
    if (!batch || !form.reportValidity()) return;
    busy(form, true); message('#schedule-error', '');
    const payload = {status, next_checkin:document.querySelector('#checkin-date').value, expected:batch.revision};
    try {
      const saved = await api(`/api/batches/${encodeURIComponent(batch.id)}`, {method:'PATCH',body:JSON.stringify(payload)});
      if (current()?.id === saved.id) changed(saved);
      refresh(); notice('Your journal is up to date.');
    } catch (error) {
      message('#schedule-error', error.message);
      if(error.status === 409) document.querySelector('#reload-journal').hidden = false;
    } finally { busy(form, false); }
  }
  form.addEventListener('submit', event => {event.preventDefault(); if(current()) save(current().status);});
  document.querySelector('#toggle-status').onclick = () => {if(current()) save(current().status === 'active' ? 'finished' : 'active');};
}

function setupNavigation(load) {
  async function navigate() {
    const hash = location.hash.slice(1);
    const isBatch = hash.startsWith('batch/');
    document.querySelector('#shelf-page').hidden = isBatch || hash === 'new';
    document.querySelector('#new').hidden = hash !== 'new';
    document.querySelector('#journal').hidden = !isBatch;
    if (isBatch) {
      document.querySelector('#journal-content').hidden = true;
      document.querySelector('#batch-name').textContent = 'Opening your journal…';
      message('#observation-error',''); message('#schedule-error','');
      try { await load(decodeURIComponent(hash.slice(6))); }
      catch { message('#journal-error','This journal address could not be opened.'); }
    }
    window.scrollTo({top:0,behavior:'instant'});
  }
  window.addEventListener('hashchange', () => {notice(''); navigate();});
  document.querySelector('#reload-journal').onclick = navigate;
  navigate();
}

setupCreation();
setupJournal();
