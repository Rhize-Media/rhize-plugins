'use strict';

// Codex has no Claude startup marker. Bind the first observed prompt to the
// native session's creation time, never to the time a thread was resumed.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const claude = require('./skill-study');
const { sha256Hex: sha, instrumentSha256 } = require('./laya-instrument');
const { privateDir, UUID, write } = claude;
const STUDY = 'codex-skill-advice-v1';
const productionRoot = () => path.join(os.homedir(), '.local/share/rhize/codex-skill-advice-study-v1');
const root = () => process.env.RHIZE_SKILL_STUDY_ROOT || productionRoot();
const fingerprints = () => sha(claude.fingerprints() + sha(fs.readFileSync(__filename, 'utf8')));

function read(file) {
  const s = fs.lstatSync(file);
  if (!s.isFile() || s.uid !== process.getuid() || (s.mode & 0o077) || s.size > 8192) throw Error('unsafe receipt');
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

const peer = () => read(path.join(claude.productionRoot(), 'config.json'));
function compatiblePeer(cfg, other) {
  return other.study === claude.STUDY && other.enabled === true && other.population === 'live'
    && Date.parse(other.start) <= Date.parse(cfg.start) && Date.now() < Date.parse(other.end)
    && ['end', 'allocation', 'index', 'instrument', 'modelRevision', 'registryRevision']
      .every(key => cfg[key] === other[key]);
}

// UserPromptSubmit can run again while one native task is still in progress.
// The previous user event then belongs to that task, not a fresh request.
function taskHold(data, sid) {
  const unknown = 'codex_unverified_turn';
  let fd;
  try {
    fd = fs.openSync(data.transcript_path, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
    const stat = fs.fstatSync(fd);
    if (!stat.isFile() || stat.uid !== process.getuid()) return unknown;
    // Tool output can put the previous user event more than a MiB behind the hook.
    const tail = Buffer.alloc(Math.min(stat.size, 2 * 1024 * 1024));
    const offset = stat.size - tail.length;
    if (fs.readSync(fd, tail, 0, tail.length, offset) !== tail.length || tail.at(-1) !== 10) return unknown;
    const lines = tail.toString('utf8').split('\n');
    for (let i = lines.length - 2; i >= (offset ? 1 : 0); i--) {
      const row = JSON.parse(lines[i]);
      if (row.type !== 'event_msg') continue;
      const event = row.payload;
      if (event.thread_id && event.thread_id !== sid) return unknown;
      if (event.type === 'item_completed' && event.item.type === 'UserMessage') return 'codex_follow_up';
      if (['task_started', 'turn_aborted', 'task_complete'].includes(event.type)) {
        return event.turn_id ? null : unknown;
      }
    }
    return offset ? unknown : null;
  } catch (_) {
    return unknown;
  } finally {
    if (fd !== undefined) fs.closeSync(fd);
  }
}

function startTurn(data, state, readThread) {
  const base = root();
  const file = path.join(base, 'config.json');
  if (!fs.existsSync(file) || state.host !== 'codex' || state.observer || data.agent_id || data.parent_session_id
      || fs.realpathSync(base) !== path.resolve(base)) return null;
  privateDir(base);
  const meta = readThread(data.transcript_path, os.homedir(), true);
  if (!meta || meta.thread_source !== 'user' || meta.forked_from_id || !UUID.test(meta.id)
      || meta.id !== state.sessionId || !data.transcript_path.endsWith('-' + meta.id + '.jsonl')
      || !data.transcript_path.startsWith(path.join(os.homedir(), '.codex/sessions/'))
      || [meta.session_id, data.thread_id, data.session_id].some(v => v && v !== meta.id)) return null;
  const surface = meta.source === 'vscode' && meta.originator === 'Codex Desktop' ? 'desktop'
    : meta.source === 'cli' && meta.originator === 'codex_cli_rs' ? 'cli' : null;
  if (!surface) return null; // In particular, codex exec can also say thread_source=user.
  const session = sha(meta.id);
  const dir = path.join(base, 'sessions', session);
  const assignment = path.join(dir, 'assignment.json');
  const cfg = read(file);
  const live = path.resolve(base) === productionRoot();
  const now = Date.now();
  const created = Date.parse(meta.timestamp);
  const valid = cfg.study === STUDY && cfg.enabled === true && cfg.allocation === 'sha256-session-50-50'
    && Date.parse(cfg.start) <= created && created <= now && now < Date.parse(cfg.end)
    && /^[a-f0-9]{64}$/.test(cfg.index) && /^[a-f0-9]{40}$/.test(cfg.modelRevision)
    && Number.isSafeInteger(cfg.registryRevision) && cfg.registryRevision > 0
    && cfg.runtime === fingerprints() && cfg.instrument === instrumentSha256()
    && (live ? cfg.population === 'live' && !process.env.RHIZE_SKILL_STUDY_ROOT
      : cfg.population === 'validation' && cfg.validationSession === meta.id);
  let active = valid;
  if (live && valid) {
    try {
      const other = peer();
      active = compatiblePeer(cfg, other) && cfg.peerConfig === sha(JSON.stringify(other));
    } catch (_) { active = false; }
  }
  // Retired sessions stay outside ordinary scoring, just as on Claude.
  if (!active) return fs.existsSync(assignment) ? { outsideSurface: true } : null;
  privateDir(path.dirname(dir));
  privateDir(dir);
  const config = sha(JSON.stringify(cfg));
  const arm = parseInt(sha(STUDY + ':' + meta.id).slice(0, 2), 16) < 128 ? 'control' : 'live';
  const identity = { study: STUDY, population: cfg.population, session, surface: live ? surface : 'validation',
    config, arm, created: meta.timestamp };
  try {
    write(assignment, { ...identity, at: new Date().toISOString() });
  } catch (err) {
    if (err.code !== 'EEXIST') throw err;
    const prior = read(assignment);
    if (Object.keys(identity).some(k => prior[k] !== identity[k])) return { outsideSurface: true };
  }
  return { dir, token: crypto.randomBytes(16).toString('hex'), cfg, arm, reason: null,
    taskHold: taskHold(data, meta.id), promptHash: sha(state.prompt) };
}

module.exports = { STUDY, UUID, productionRoot, root, privateDir, write, fingerprints, peer, compatiblePeer, startTurn };
