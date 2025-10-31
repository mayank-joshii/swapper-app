// Minimal client-side app for SlotSwapper (robust IDs) - Fixed API paths + debug
const API_BASE = window.SS_API_BASE || 'http://127.0.0.1:8000';

function getAuthHeaders() {
  const token = localStorage.getItem('slotswapper_access');
  return token ? { 'Authorization': 'Bearer ' + token } : {};
}

async function api(path, opts = {}) {
  // Add debug header info and ensure Content-Type when body present
  opts.headers = Object.assign(
    (opts.body ? { 'Content-Type': 'application/json' } : {}),
    opts.headers || {},
    getAuthHeaders()
  );
  const full = API_BASE + path;
  console.log('[api] ->', full, opts);
  let res;
  try {
    res = await fetch(full, opts);
  } catch (err) {
    console.error('[api] fetch failed', err);
    throw err;
  }
  let bodyText = '';
  try { bodyText = await res.clone().text(); } catch(e){/*ignore*/ }
  console.log('[api] <-', res.status, bodyText);
  if (res.status === 401) {
    console.warn('unauthorized, redirecting to login');
    if (!window.location.pathname.startsWith('/login') && !window.location.pathname.startsWith('/signup')) {
      window.location = '/login/';
    }
  }
  return res;
}

// Helper to read a value from a list of possible element IDs (first found)
function readFirst(...ids) {
  for (const id of ids) {
    const el = document.getElementById(id);
    if (el) return el.value;
  }
  return '';
}

// Helper to get element by any of several IDs
function getEl(...ids) {
  for (const id of ids) {
    const el = document.getElementById(id);
    if (el) return el;
  }
  return null;
}

// --- NAV links rendering ---
function renderNav() {
  const nav = document.getElementById('nav-links');
  if (!nav) return;
  const token = localStorage.getItem('slotswapper_access');
  if (token) {
    nav.innerHTML = `
      <div class="d-flex gap-2">
        <a class="btn btn-sm btn-outline-primary" href="/">Dashboard</a>
        <a class="btn btn-sm btn-outline-secondary" href="/marketplace/">Marketplace</a>
        <a class="btn btn-sm btn-outline-secondary" href="/requests/">Requests</a>
        <button id="logout-btn" class="btn btn-sm btn-danger">Logout</button>
      </div>`;
    const lb = document.getElementById('logout-btn');
    if (lb) lb.addEventListener('click', () => {
      localStorage.removeItem('slotswapper_access');
      localStorage.removeItem('slotswapper_refresh');
      window.location = '/login/';
    });
  } else {
    nav.innerHTML = `
      <div class="d-flex gap-2">
        <a class="btn btn-sm btn-outline-primary" href="/login/">Login</a>
        <a class="btn btn-sm btn-outline-success" href="/signup/">Signup</a>
      </div>`;
  }
}

// --- Auth handlers (support multiple field IDs) ---
async function handleSignup(event) {
  event.preventDefault();
  const username = readFirst('signup-username', 'username');
  const email = readFirst('signup-email', 'email');
  const first_name = readFirst('signup-first', 'first_name');
  const last_name = readFirst('signup-last', 'last_name');
  const password = readFirst('signup-pass', 'password', 'password1', 'pass');
  const password2 = readFirst('signup-pass2', 'password2', 'confirm');

  if (!username || !password) {
    alert('Please enter username and password.');
    return;
  }
  if (password !== password2) {
    alert('Passwords do not match.');
    return;
  }

  const res = await api('/signup/', {
    method: 'POST',
    body: JSON.stringify({ username, email, first_name, last_name, password, password2 })
  });

  if (res.ok) {
    const json = await res.json();
    if (json.access) localStorage.setItem('slotswapper_access', json.access);
    if (json.refresh) localStorage.setItem('slotswapper_refresh', json.refresh);
    window.location = '/';
  } else {
    const err = await res.json().catch(() => ({ detail: 'Signup failed' }));
    console.error('Signup error', err);
    const errEl = getEl('signup-error');
    if (errEl) errEl.innerText = JSON.stringify(err);
    else alert('Signup failed: ' + JSON.stringify(err));
  }
}

async function handleLogin(event) {
  event.preventDefault();
  const username = readFirst('login-username', 'username');
  const password = readFirst('login-password', 'password');

  if (!username || !password) {
    alert('Please enter username and password.');
    return;
  }

  const res = await api('/api/auth/token/', {
    method: 'POST',
    body: JSON.stringify({ username, password })
  });

  const data = await res.json().catch(() => ({}));
  if (res.ok && data.access) {
    localStorage.setItem('slotswapper_access', data.access);
    if (data.refresh) localStorage.setItem('slotswapper_refresh', data.refresh);
    window.location = '/';
  } else {
    console.error('Login failed', data);
    const errEl = getEl('login-error');
    if (errEl) errEl.innerText = JSON.stringify(data);
    else alert('Login failed: ' + JSON.stringify(data));
  }
}

// --- Event management (Dashboard) ---
async function loadEvents() {
  const list = getEl('events-list', 'my-events');
  if (!list) return;
  const res = await api('/events/');
  if (!res.ok) {
    list.innerHTML = '<div class="text-danger">Failed to load events</div>';
    return;
  }
  const data = await res.json();
  list.innerHTML = '';
  (data || []).forEach(ev => {
    const outer = document.createElement('div');
    outer.className = 'event-card p-2 border-bottom d-flex justify-content-between align-items-center';
    const left = document.createElement('div');
    left.innerHTML = `<div class="fw-semibold">${ev.title} <span class="small-muted">(${ev.status})</span></div><div class="small-muted">${ev.start_time} — ${ev.end_time}</div>`;
    outer.appendChild(left);

    const controls = document.createElement('div');
    if (ev.status === 'BUSY') {
      const btn = document.createElement('button');
      btn.className = 'btn btn-sm btn-warning';
      btn.innerText = 'Make Swappable';
      btn.onclick = async () => {
        const r = await api(`/api/events/${ev.id}/`, { method: 'PUT', body: JSON.stringify({ title: ev.title, start_time: ev.start_time, end_time: ev.end_time, status: 'SWAPPABLE' }) });
        if (r.ok) loadEvents();
        else alert('Error updating slot');
      };
      controls.appendChild(btn);
    } else if (ev.status === 'SWAPPABLE') {
      const span = document.createElement('span');
      span.className = 'badge bg-success';
      span.innerText = 'Swappable';
      controls.appendChild(span);
    } else {
      const span = document.createElement('span');
      span.className = 'badge bg-secondary';
      span.innerText = ev.status;
      controls.appendChild(span);
    }
    outer.appendChild(controls);
    list.appendChild(outer);
  });
}

async function handleCreateEvent(e) {
  e.preventDefault();
  const title = readFirst('ev-title', 'title');
  const start_time = readFirst('ev-start', 'start_time');
  const end_time = readFirst('ev-end', 'end_time');
  if (!title || !start_time || !end_time) {
    const err = getEl('create-error');
    if (err) err.innerText = 'All fields are required';
    else alert('All fields required');
    return;
  }
  const res = await api('/events/', { method: 'POST', body: JSON.stringify({ title, start_time, end_time, status: 'BUSY' }) });
  if (res.ok) {
    (getEl('ev-title') || {}).value = '';
    (getEl('ev-start') || {}).value = '';
    (getEl('ev-end') || {}).value = '';
    await loadEvents();
  } else {
    const err = await res.json().catch(() => ({ detail: 'Failed' }));
    const el = getEl('create-error');
    if (el) el.innerText = JSON.stringify(err);
    else alert(JSON.stringify(err));
  }
}

// --- Marketplace ---
async function loadMarketplace() {
  const list = getEl('market-list', 'marketplace');
  if (!list) return;
  const res = await api('/swappable-slots/');
  if (!res.ok) {
    list.innerHTML = '<div class="text-danger">Failed to load marketplace</div>';
    return;
  }
  const data = await res.json();
  list.innerHTML = '';
  (data || []).forEach(slot => {
    const node = document.createElement('div');
    node.className = 'p-3 border-bottom d-flex justify-content-between align-items-center';
    node.innerHTML = `<div><div class="fw-semibold">${slot.title}</div><div class="small-muted">${slot.start_time} — ${slot.end_time}</div><div class="small-muted">Owner: ${slot.owner?.username || slot.owner}</div></div>`;
    const btn = document.createElement('button');
    btn.className = 'btn btn-sm btn-primary';
    btn.innerText = 'Request Swap';
    btn.onclick = () => openSwapModal(slot);
    node.appendChild(btn);
    list.appendChild(node);
  });
}

// Swap modal (bootstrap-based) - opens modal and populates choices
async function openSwapModal(slot) {
  const modalEl = document.getElementById('swapModal');
  if (!modalEl) {
    alert('Swap modal not available');
    return;
  }
  const target = document.getElementById('modal-target');
  if (target) target.innerText = `${slot.title} — ${slot.start_time} → ${slot.end_time}`;

  const myRes = await api('/events/');
  const myEvents = myRes.ok ? await myRes.json() : [];
  const sw = (myEvents || []).filter(e => e.status === 'SWAPPABLE');

  const container = document.getElementById('modal-my-swappables');
  if (container) {
    container.innerHTML = '';
    if (sw.length === 0) container.innerHTML = '<div class="text-muted">No swappable slots.</div>';
    sw.forEach(s => {
      const r = document.createElement('div');
      r.className = 'form-check';
      r.innerHTML = `<input class="form-check-input" type="radio" name="offer-slot" id="offer-${s.id}" value="${s.id}"> <label class="form-check-label" for="offer-${s.id}">${s.title} — ${s.start_time}</label>`;
      container.appendChild(r);
    });
  }

  const sendBtn = document.getElementById('modal-request');
  if (sendBtn) {
    sendBtn.onclick = async () => {
      const selected = document.querySelector('input[name="offer-slot"]:checked');
      if (!selected) return alert('Select one of your swappable slots');
      const mySlotId = parseInt(selected.value);
      const theirSlotId = parseInt(slot.id);
      const r = await api('/swap-request/', { method: 'POST', body: JSON.stringify({ mySlotId, theirSlotId }) });
      if (r.ok) {
        alert('Swap request sent');
        const bs = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
        bs.hide();
        await loadEvents();
        await loadMarketplace();
      } else {
        const e = await r.json().catch(()=>({detail:'error'}));
        alert('Error: ' + JSON.stringify(e));
      }
    };
  }

  const bs = bootstrap.Modal.getOrCreateInstance(modalEl);
  bs.show();
}

// --- Requests ---
async function loadRequests() {
  const incEl = getEl('incoming-list', 'incoming-requests');
  const outEl = getEl('outgoing-list', 'outgoing-requests');
  if (!incEl && !outEl) return;
  const res = await api('/swap-requests/');
  if (!res.ok) {
    if (incEl) incEl.innerHTML = '<div class="text-danger">Failed to load</div>';
    return;
  }
  const json = await res.json();
  const incoming = json.incoming || [];
  const outgoing = json.outgoing || [];

  if (incEl) {
    incEl.innerHTML = '';
    incoming.forEach(r => {
      const div = document.createElement('div');
      div.className = 'p-2 border-bottom';
      div.innerHTML = `<div class="fw-semibold">From: ${r.requester.username}</div><div class="small-muted">Offer: ${r.my_slot.title} — For: ${r.their_slot.title}</div>`;
      const a = document.createElement('button'); a.className='btn btn-success btn-sm me-2'; a.innerText='Accept';
a.onclick = async () => {
  const body = JSON.stringify({ action: 'accept' });
  console.log('>> responding to swap (accept) id=', r.id, 'body=', body);
  const s = await api(`/api/swap-response/${r.id}/`, { method: 'POST', body });
  if (s.ok) {
    await loadRequests(); await loadEvents(); await loadMarketplace();
  } else {
    const err = await s.json().catch(()=>({ detail: 'unknown error' }));
    console.error('Swap accept failed', err);
    alert('Swap accept failed: ' + JSON.stringify(err));
  }
};

const b = document.createElement('button'); b.className='btn btn-danger btn-sm'; b.innerText='Reject';
b.onclick = async () => {
  const body = JSON.stringify({ action: 'reject' });
  console.log('>> responding to swap (reject) id=', r.id, 'body=', body);
  const s = await api(`/api/swap-response/${r.id}/`, { method: 'POST', body });
  if (s.ok) {
    await loadRequests(); await loadEvents();
  } else {
    const err = await s.json().catch(()=>({ detail: 'unknown error' }));
    console.error('Swap reject failed', err);
    alert('Swap reject failed: ' + JSON.stringify(err));
  }
};

    });
  }

  if (outEl) {
    outEl.innerHTML = '';
    outgoing.forEach(r => {
      const d = document.createElement('div'); d.className = 'p-2 border-bottom';
      d.innerHTML = `<div class="fw-semibold">To: ${r.responder.username}</div><div class="small-muted">Offer: ${r.my_slot.title} → ${r.their_slot.title} — ${r.status}</div>`;
      outEl.appendChild(d);
    });
  }
}

// --- Boot logic ---
document.addEventListener('DOMContentLoaded', () => {
  try {
    renderNav();

    // Attach forms (account for different IDs in templates)
    const signupForm = getEl('signup-form');
    if (signupForm) signupForm.addEventListener('submit', handleSignup);

    const loginForm = getEl('login-form');
    if (loginForm) loginForm.addEventListener('submit', handleLogin);

    const createForm = getEl('create-event-form', 'create-event-form');
    if (createForm) createForm.addEventListener('submit', handleCreateEvent);

    // Load lists (if present on page)
    loadEvents();
    loadMarketplace();
    loadRequests();
  } catch (err) {
    console.error('App init error', err);
  }
});
