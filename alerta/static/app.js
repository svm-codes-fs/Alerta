const $ = id => document.getElementById(id);
const post = (url, body) => fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'},
  body: JSON.stringify(body || {})}).then(r => r.json());

// ---------- live status ----------
async function refresh() {
  let s;
  try { s = await fetch('/api/status').then(r => r.json()); }
  catch { $('error').textContent = 'Lost connection to the Alerta server.'; $('error').classList.remove('hidden'); return; }

  $('error').textContent = s.error || '';
  $('error').classList.toggle('hidden', !s.error);
  const lv = s.level || 0;
  $('pill').textContent = s.level_name; $('pill').className = 'pill level' + lv;
  $('levelName').textContent = s.level_name;
  document.querySelectorAll('.levels span').forEach(e => e.classList.toggle('on', +e.dataset.l <= lv && lv > 0));
  $('videoWrap').className = 'video-wrap' + (lv ? ' l' + lv : '');
  $('banner').textContent = s.distracted ? 'LOOK AT THE ROAD' : 'WAKE UP!';
  $('banner').classList.toggle('hidden', !(s.distracted || lv === 3));
  if (s.fps !== undefined) $('fps').textContent = s.fps + ' fps';
  $('session').textContent = `Session ${s.session_minutes ?? 0} min · ${s.alarms_total ?? 0} alarms`;
  $('pauseBtn').textContent = s.paused ? 'Resume camera' : 'Pause camera';

  // eyes + openness vs personal threshold (feature 8)
  $('eyeState').textContent = s.eye_state ? s.eye_state[0].toUpperCase() + s.eye_state.slice(1) : '–';
  const p = s.p_open ?? 0;
  $('openBar').style.width = (p * 100) + '%';
  $('thrMark').style.left = ((s.threshold ?? .5) * 100) + '%';
  $('openText').textContent = s.p_open == null ? 'openness –'
    : `openness ${p.toFixed(2)} · closed below ${(+s.threshold).toFixed(2)}`;
  $('closedFor').textContent = (s.closed_for ?? 0).toFixed(1) + ' s';

  // blink rate (feature 4)
  $('bpm').textContent = s.blinks_per_min == null ? 'measuring…' : s.blinks_per_min + ' /min';
  $('blinkLen').textContent = s.avg_blink_ms == null ? 'avg blink –' : `avg blink ${s.avg_blink_ms} ms`
    + (s.avg_blink_ms > 400 ? ' · slow blinks' : '');

  // distraction (feature 6)
  $('attention').textContent = s.distracted ? 'Distracted' : (s.face ? 'On road' : 'Face lost');
  $('noFace').textContent = s.face ? 'face in view' : `no face for ${s.no_face_for} s`;

  // night mode (feature 9)
  $('nightInfo').textContent = `Brightness ${s.brightness ?? '–'} · enhancement ${s.night_active ? 'ON' : 'off'}`;

  // calibration progress
  $('calibProg').classList.toggle('hidden', !s.calibrating);
  if (s.calibrating) $('calibProg').firstElementChild.style.width = (s.calib_progress * 100) + '%';
  $('calibMsg').textContent = s.calib_message || (s.baseline_open != null
    ? `Calibrated: your openness ${s.baseline_open}, closed below ${s.threshold}` : 'Not calibrated (default threshold 0.5)');
  $('calibBtn').disabled = s.calibrating;

  // emergency alert status (feature 11): one line per channel
  const a = s.alerts || {}, ch = a.channels || {};
  const chanMsg = (c, missing) => !c ? '' : c.sending ? 'Sending…'
    : c.last_error && c.configured ? 'Last send failed: ' + c.last_error
    : c.last_sent ? 'Last message sent at ' + new Date(c.last_sent * 1000).toLocaleTimeString()
    : !c.configured ? missing
    : a.enabled ? `Armed · ${s.critical_recent} critical alarm(s) in last 10 min` : 'Ready for SOS · automatic alerts off';
  $('tgMsg').textContent = chanMsg(ch.Telegram, 'Not set up: bot token and chat id missing');
  $('emMsg').textContent = chanMsg(ch.Email, 'Not set up: Gmail, App Password and recipient missing');

  $('log').innerHTML = (s.events || []).map(e =>
    `<tr><td>${e.time}</td><td>${e.event}</td><td>${e.detail}</td></tr>`).join('')
    || '<tr><td colspan="3" class="muted">No events yet</td></tr>';
}
setInterval(refresh, 250);
refresh();

// ---------- controls ----------
function showSettings(c) {
  document.querySelectorAll('#night button').forEach(b => b.classList.toggle('on', b.dataset.v === c.night_mode));
  $('volume').value = c.volume; $('muted').checked = c.muted; $('distract').value = c.distraction_seconds;
  $('mirror').checked = c.mirror;
  $('calibSecs').value = c.calib_seconds; showCalibSecs();
}
function showCalibSecs() {
  $('calibSecsVal').textContent = $('calibSecs').value + ' s';
  $('calibSecsText').textContent = $('calibSecs').value;
}
$('calibSecs').oninput = showCalibSecs;
$('calibSecs').onchange = () => post('/api/settings', {calib_seconds: +$('calibSecs').value}).then(showSettings);
fetch('/api/settings').then(r => r.json()).then(showSettings);
document.querySelectorAll('#night button').forEach(b =>
  b.onclick = () => post('/api/settings', {night_mode: b.dataset.v}).then(showSettings));
$('volume').oninput = () => post('/api/settings', {volume: +$('volume').value});
$('muted').onchange = () => post('/api/settings', {muted: $('muted').checked});
$('mirror').onchange = () => post('/api/settings', {mirror: $('mirror').checked});
$('distract').onchange = () => post('/api/settings', {distraction_seconds: +$('distract').value}).then(showSettings);
$('calibBtn').onclick = () => post('/api/calibrate');
$('calibReset').onclick = () => post('/api/settings', {reset_calibration: true});
$('pauseBtn').onclick = () => post('/api/pause', {paused: $('pauseBtn').textContent.startsWith('Pause')});

function showTelegram(c) {
  $('tgEnabled').checked = c.enabled; $('tgChat').value = c.chat_id; $('tgAfter').value = c.emergency_after;
  $('tgUnresp').value = c.unresponsive_seconds;
  $('tgToken').value = ''; $('tgToken').placeholder = c.token_saved ? 'saved (leave blank to keep)' : 'from @BotFather';
}
fetch('/api/telegram').then(r => r.json()).then(showTelegram);
$('tgSave').onclick = () => post('/api/telegram', {enabled: $('tgEnabled').checked, bot_token: $('tgToken').value,
  chat_id: $('tgChat').value, emergency_after: +$('tgAfter').value,
  unresponsive_seconds: +$('tgUnresp').value}).then(showTelegram);
$('sosBtn').onclick = () => {
  if (!confirm('Send an SOS emergency message now?')) return;
  post('/api/sos').then(r => alert(r.ok ? 'SOS sent.' : 'SOS not sent: ' + r.error));
};
$('tgTest').onclick = () => post('/api/telegram/test').then(r => { if (!r.ok) $('tgMsg').textContent = r.error; });

function showEmail(c) {
  $('emAddr').value = c.address; $('emTo').value = c.to;
  $('emPass').value = ''; $('emPass').placeholder = c.password_saved ? 'saved (leave blank to keep)' : '16 letters from Google';
}
fetch('/api/email').then(r => r.json()).then(showEmail);
$('emSave').onclick = () => post('/api/email', {address: $('emAddr').value, app_password: $('emPass').value,
  to: $('emTo').value}).then(showEmail);
$('emTest').onclick = () => post('/api/email/test').then(r => { if (!r.ok) $('emMsg').textContent = r.error; });
