/** Fetch JSON through the single application boundary. */
export async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {headers: {'Content-Type': 'application/json'}, ...options});
  } catch {
    throw new Error('We could not reach your journal. Your text is still here; please try again.');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = typeof data?.detail === 'string' ? data.detail : 'Please check the fields and try again.';
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

/** Build nodes using textContent so observations never become markup. */
export function el(tag, className = '', text = '') {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

/** Local calendar date, independent of UTC midnight and daylight-saving time. */
export function today() {
  const date = new Date();
  return [date.getFullYear(), String(date.getMonth()+1).padStart(2,'0'), String(date.getDate()).padStart(2,'0')].join('-');
}

export function dayNumber(value) {
  const [year, month, day] = value.split('-').map(Number);
  return Date.UTC(year, month - 1, day) / 86400000;
}

export function formatDate(value) {
  return new Date(`${value}T12:00:00`).toLocaleDateString('en-GB', {day:'2-digit', month:'short'});
}

export function illustration(batch, number = '') {
  const tone = batch.kind === 'tea' ? 'gold' : batch.kind === 'starter' ? 'starter' : batch.kind === 'other' ? 'other' : /kimchi/i.test(batch.name) ? 'rose' : '';
  const art = el('div', `art ${tone}`);
  art.setAttribute('aria-hidden', 'true');
  art.append(el('span', 'stamp', `${number ? `NO. ${number} / ` : ''}${batch.kind.toUpperCase()}${batch.sample ? ' / SAMPLE' : ''}`));
  const jar = el('div', 'jar');
  const label = el('div', 'label', batch.name);
  label.append(el('small', '', formatDate(batch.started_on).toUpperCase()));
  jar.append(el('div', 'food'), label);
  art.append(jar);
  return art;
}
