'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const { spawnSync } = require('node:child_process');

// Pin the native Desktop worker that launched this hook, including its process birth time.
// Desktop background jobs can inherit the same entrypoint environment as an interactive window.
function desktopProcess() {
  if (process.platform !== 'darwin') return null;
  let pid = process.ppid;
  for (let depth = 0; depth < 6 && pid > 1; depth++) {
    const result = spawnSync('/bin/ps', ['-p', String(pid), '-o', 'ppid=,lstart=,comm='], {
      encoding: 'utf8', timeout: 150, stdio: ['ignore', 'pipe', 'ignore'],
      env: { LC_ALL: 'C', TZ: 'UTC' },
    });
    if (result.status !== 0) return null;
    const row = result.stdout.trim().match(/^(\d+)\s+(\w{3}\s+\w{3}\s+\d+\s+[\d:]+\s+\d{4})\s+(.+)$/);
    if (!row) return null;
    if (path.basename(row[3]) === 'claude') {
      return row[3].endsWith('/claude.app/Contents/MacOS/claude') ? { pid, birth: row[2].replace(/\s+/g, ' ') } : null;
    }
    pid = Number(row[1]);
  }
  return null;
}

function projectHash(cwd) {
  return crypto.createHash('sha256').update(fs.realpathSync(cwd)).digest('hex');
}

function desktopRegistration(owner, session, project) {
  const base = process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude');
  const file = path.join(base, 'sessions', owner.pid + '.json');
  let fd;
  try {
    fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
    const s = fs.fstatSync(fd);
    if (!s.isFile() || s.uid !== process.getuid() || (s.mode & 0o022) || s.size > 16384) return false;
    const r = JSON.parse(fs.readFileSync(fd, 'utf8'));
    return r.pid === owner.pid && r.procStart?.trim().replace(/\s+/g, ' ') === owner.birth
      && r.entrypoint === 'claude-desktop' && r.kind === 'interactive'
      && r.sessionId === session && (!project || projectHash(r.cwd) === project)
      && typeof r.version === 'string' && r.version ? r.version : false;
  } catch (err) {
    return err.code === 'ENOENT' ? null : false;
  } finally { if (fd !== undefined) fs.closeSync(fd); }
}

module.exports = { desktopProcess, desktopRegistration, projectHash };
