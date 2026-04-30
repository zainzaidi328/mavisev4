/* ═══════════════════════════════════════
   MAVISE SPA — Application Logic
   ═══════════════════════════════════════ */

const API = '';  // Same origin

// ── STATE ──
let state = {
  loggedIn: false,
  userId: null,
  username: null,
  currentPage: 'auth',
  enhancedBlob: null,
  videoName: null,
  subtitlesVtt: null,
};

// ── DOM REFS ──
const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

// ── TOAST ──
function showToast(msg, duration = 3000) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), duration);
}

// ── PAGE NAVIGATION ──
function navigateTo(page) {
  state.currentPage = page;
  $$('.page').forEach(p => p.classList.remove('active'));
  const target = $(`#page-${page}`);
  if (target) target.classList.add('active');

  // Nav link active states
  $$('.nav-link[data-page]').forEach(l => {
    l.classList.toggle('active', l.dataset.page === page);
  });

  // Show/hide nav and footer
  const nav = $('#main-nav');
  const footer = $('#main-footer');
  if (page === 'auth') {
    nav.style.display = 'none';
    footer.style.display = 'block';
  } else {
    nav.style.display = 'flex';
    footer.style.display = 'block';
  }

  // Load page data
  if (page === 'dashboard') loadDashboard();
  if (page === 'saved') loadSavedVideos();

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── AUTH ──
$('#show-signup-btn').addEventListener('click', () => {
  $('#login-form').style.display = 'none';
  $('#signup-form').style.display = 'block';
  $('#login-error').style.display = 'none';
});

$('#show-login-btn').addEventListener('click', () => {
  $('#signup-form').style.display = 'none';
  $('#login-form').style.display = 'block';
  $('#signup-error').style.display = 'none';
  $('#signup-success').style.display = 'none';
});

$('#login-btn').addEventListener('click', async () => {
  const user = $('#login-user').value.trim();
  const pass = $('#login-pass').value;
  if (!user || !pass) { showError('login-error', 'Please fill in all fields.'); return; }
  try {
    const res = await fetch(`${API}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: user, password: pass }),
    });
    const data = await res.json();
    if (res.ok && data.user_id) {
      state.loggedIn = true;
      state.userId = data.user_id;
      state.username = user;
      $('#nav-username').textContent = user;
      showToast('Signed in successfully');
      navigateTo('dashboard');
    } else {
      showError('login-error', data.detail || 'Invalid credentials');
    }
  } catch (e) {
    showError('login-error', 'Cannot reach server');
  }
});

$('#login-pass').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') $('#login-btn').click();
});

$('#signup-btn').addEventListener('click', async () => {
  const user = $('#signup-user').value.trim();
  const pass = $('#signup-pass').value;
  if (!user || !pass) { showError('signup-error', 'Please fill in all fields.'); return; }
  try {
    const res = await fetch(`${API}/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: user, password: pass }),
    });
    const data = await res.json();
    if (res.ok && data.success) {
      $('#signup-error').style.display = 'none';
      const s = $('#signup-success');
      s.textContent = 'Account created! You can now sign in.';
      s.style.display = 'block';
      setTimeout(() => {
        $('#signup-form').style.display = 'none';
        $('#login-form').style.display = 'block';
        s.style.display = 'none';
      }, 1500);
    } else {
      showError('signup-error', data.detail || 'Username already exists');
    }
  } catch (e) {
    showError('signup-error', 'Cannot reach server');
  }
});

$('#signup-pass').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') $('#signup-btn').click();
});

$('#nav-logout').addEventListener('click', () => {
  state.loggedIn = false;
  state.userId = null;
  state.username = null;
  navigateTo('auth');
  showToast('Signed out');
});

function showError(id, msg) {
  const el = $(`#${id}`);
  el.textContent = msg;
  el.style.display = 'block';
}

// ── NAV LINKS ──
$$('.nav-link[data-page]').forEach(link => {
  link.addEventListener('click', () => navigateTo(link.dataset.page));
});
$$('.footer-link[data-page]').forEach(link => {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    if (state.loggedIn) navigateTo(link.dataset.page);
  });
});

// ── DASHBOARD ──
let activityChart = null;

async function loadDashboard() {
  try {
    const res = await fetch(`${API}/user/stats?user_id=${state.userId}`);
    const data = await res.json();
    $('#stat-total').textContent = data.total || 0;

    // Chart
    if (data.timeline && data.timeline.length > 0) {
      const labels = data.timeline.map(t => t[0]);
      const values = data.timeline.map(t => t[1]);
      renderChart(labels, values);
    } else {
      renderChart([], []);
    }

    // Recent
    const recentEl = $('#recent-activity');
    if (data.recent && data.recent.length > 0) {
      recentEl.innerHTML = data.recent.map(v => {
        const name = v[0].length > 22 ? v[0].substring(0, 19) + '…' : v[0];
        const date = v[1].split(' ')[0] || v[1];
        return `<div class="activity-item"><div class="activity-name">${name}</div><div class="activity-date">${date}</div></div>`;
      }).join('');
    } else {
      recentEl.innerHTML = '<div class="msg-info">No recent activity yet.</div>';
    }
  } catch (e) {
    console.error('Dashboard load error:', e);
  }
}

function renderChart(labels, values) {
  const ctx = $('#activity-chart');
  if (activityChart) activityChart.destroy();

  if (labels.length === 0) {
    activityChart = new Chart(ctx, {
      type: 'line',
      data: { labels: ['No data'], datasets: [{ data: [0], borderColor: '#d9d9d9', backgroundColor: 'rgba(17,17,17,0.03)', fill: true }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
    });
    return;
  }

  activityChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Videos Enhanced',
        data: values,
        borderColor: '#111111',
        borderWidth: 2,
        backgroundColor: 'rgba(17,17,17,0.06)',
        fill: true,
        tension: 0.35,
        pointBackgroundColor: '#111111',
        pointRadius: 4,
        pointHoverRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false }, ticks: { font: { family: 'Satoshi', size: 11 }, color: '#838282' } },
        y: { grid: { color: 'rgba(17,17,17,0.06)' }, ticks: { font: { family: 'Satoshi', size: 11 }, color: '#838282', stepSize: 1 } }
      }
    }
  });
}

// ── STUDIO: FILE UPLOADS ──
let videoFile = null;
let audioFile = null;

$('#video-input').addEventListener('change', (e) => {
  videoFile = e.target.files[0];
  if (videoFile) {
    $('#video-preview').style.display = 'block';
    $('#preview-player').src = URL.createObjectURL(videoFile);
    $('#video-filename').textContent = videoFile.name;
    $('#enhance-btn').disabled = false;
  }
});

$('#audio-input').addEventListener('change', (e) => {
  audioFile = e.target.files[0];
  if (audioFile) {
    $('#audio-filename').textContent = `Audio: ${audioFile.name}`;
  }
});

// Drag & drop for video
const vz = $('#video-upload-zone');
vz.addEventListener('dragover', (e) => { e.preventDefault(); vz.classList.add('dragover'); });
vz.addEventListener('dragleave', () => vz.classList.remove('dragover'));
vz.addEventListener('drop', (e) => {
  e.preventDefault(); vz.classList.remove('dragover');
  if (e.dataTransfer.files[0]) {
    videoFile = e.dataTransfer.files[0];
    $('#video-preview').style.display = 'block';
    $('#preview-player').src = URL.createObjectURL(videoFile);
    $('#video-filename').textContent = videoFile.name;
    $('#enhance-btn').disabled = false;
  }
});

// ── STUDIO: ENHANCE ──
$('#enhance-btn').addEventListener('click', async () => {
  if (!videoFile) return;

  // Show progress
  $('#output-placeholder').style.display = 'none';
  $('#output-result').style.display = 'none';
  $('#output-progress').style.display = 'block';

  const fill = $('#progress-fill');
  const status = $('#progress-status');

  fill.style.width = '15%';
  status.textContent = 'Initializing deep learning encoders…';

  const formData = new FormData();
  formData.append('video', videoFile);
  if (audioFile) formData.append('audio', audioFile);

  try {
    fill.style.width = '30%';
    status.textContent = 'Processing audio-visual features…';

    const res = await fetch(`${API}/enhance`, {
      method: 'POST',
      body: formData,
    });

    fill.style.width = '80%';
    status.textContent = 'Finalizing output…';

    if (!res.ok) {
      const err = await res.text();
      throw new Error(err);
    }

    const blob = await res.blob();

    // Try to unzip
    try {
      const JSZip = window.JSZip;
      if (JSZip) {
        const zip = await JSZip.loadAsync(blob);
        const videoBlob = await zip.file('enhanced_video.mp4').async('blob');
        state.enhancedBlob = videoBlob;
        const vttFile = zip.file('subtitles.vtt');
        state.subtitlesVtt = vttFile ? await vttFile.async('string') : null;
      } else {
        // No JSZip, try manual zip parsing or fallback
        state.enhancedBlob = blob;
        state.subtitlesVtt = null;
      }
    } catch (zipErr) {
      // Not a zip, treat as raw video
      state.enhancedBlob = blob;
      state.subtitlesVtt = null;
    }

    state.videoName = videoFile.name;
    fill.style.width = '100%';
    status.textContent = 'Enhancement complete.';

    setTimeout(() => {
      $('#output-progress').style.display = 'none';
      showResult();
    }, 600);

    showToast('Enhancement complete!');

  } catch (e) {
    fill.style.width = '0%';
    status.textContent = '';
    $('#output-progress').style.display = 'none';
    $('#output-placeholder').style.display = 'block';
    $('#output-placeholder').className = 'msg-error';
    $('#output-placeholder').textContent = `Error: ${e.message}`;
  }
});

function showResult() {
  const resultDiv = $('#output-result');
  resultDiv.style.display = 'block';

  const player = $('#result-player');
  const url = URL.createObjectURL(state.enhancedBlob);
  player.src = url;

  // Add subtitles if available
  player.querySelectorAll('track').forEach(t => t.remove());
  if (state.subtitlesVtt) {
    const track = document.createElement('track');
    track.kind = 'subtitles';
    track.label = 'English';
    track.srclang = 'en';
    track.default = true;
    track.src = URL.createObjectURL(new Blob([state.subtitlesVtt], { type: 'text/vtt' }));
    player.appendChild(track);
  }

  // Download button
  const dlBtn = $('#download-btn');
  dlBtn.href = url;
  dlBtn.download = `enhanced_${state.videoName || 'video.mp4'}`;
}

// ── STUDIO: SAVE ──
$('#save-btn').addEventListener('click', async () => {
  if (!state.enhancedBlob) return;

  const formData = new FormData();
  formData.append('video', state.enhancedBlob, `enhanced_${state.videoName || 'video.mp4'}`);
  formData.append('user_id', state.userId);
  formData.append('original_name', state.videoName || 'Unknown.mp4');
  if (state.subtitlesVtt) {
    formData.append('subtitles', new Blob([state.subtitlesVtt], { type: 'text/vtt' }), 'subtitles.vtt');
  }

  try {
    const res = await fetch(`${API}/user/save-video`, {
      method: 'POST',
      body: formData,
    });
    if (res.ok) {
      showToast('Saved to your account!');
    } else {
      showToast('Failed to save');
    }
  } catch (e) {
    showToast('Error saving video');
  }
});

// ── SAVED VIDEOS ──
async function loadSavedVideos() {
  try {
    const res = await fetch(`${API}/user/videos?user_id=${state.userId}`);
    const data = await res.json();
    const grid = $('#saved-grid');
    const empty = $('#saved-empty');

    if (!data.videos || data.videos.length === 0) {
      grid.innerHTML = '';
      grid.style.display = 'none';
      empty.style.display = 'block';
      return;
    }

    empty.style.display = 'none';
    grid.style.display = 'grid';
    grid.innerHTML = data.videos.map(v => {
      let trackHtml = '';
      if (v.has_vtt) {
        trackHtml = `<track kind="subtitles" label="English" srclang="en" default src="/saved_videos/${v.vtt_filename}">`;
      }
      return `
      <div class="card">
        <div class="section-label">${v.created_at}</div>
        <h4 style="font-size:1.05rem;margin-bottom:0.8rem;">${v.original_name}</h4>
        <div class="video-container">
          <video controls preload="metadata" src="/saved_videos/${v.filename}">${trackHtml}</video>
        </div>
        <a class="btn btn-secondary btn-full btn-sm" href="/saved_videos/${v.filename}" download="history_${v.original_name}" style="margin-top:0.5rem;">
          ↓ Download
        </a>
      </div>`;
    }).join('');

  } catch (e) {
    console.error('Failed to load saved videos:', e);
  }
}

// ── INIT ──
navigateTo('auth');
