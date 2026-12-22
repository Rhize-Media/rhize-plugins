'use strict';
// Select fixed credential procedure guidance; permission and GUI denies remain independent.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { performance } = require('perf_hooks');
const catalog = require('../catalog/credential-workflows.json');
const { readDecisionConfig } = require('./lib/decision-registry.js');
const { callChoice, commitProbeCache } = require('./lib/laya-client.js');
const { canonicalJson, sha256Hex, instrumentSha256 } = require('./lib/laya-instrument.js');
const { defaultRoot, policySha256 } = require('./lib/typed-decisions.js');

const POLICY = 'credential-cli-v1';
const MAX_INPUT = 1 << 20;
const SOURCE_TOOLS = new Set(['read', 'write', 'edit', 'multiedit', 'notebookedit', 'apply_patch']);
const FIELDS = new Set(['code', 'command', 'cmd', 'script', 'input']);

// Rename and delete are decided per clause, so a verb never borrows an object from another clause.
// A full stop or a colon ends a clause only before white space or the end, so `claude-code:NAME` and `config.json` stay whole.
const CLAUSE_BREAK = /[!?,;\r\n]+|[.:]+(?=\s|$)|\b(?:and\s+then|then|before|after)\b/i;
// A negator anywhere before the verb or command, in the same clause, cancels that clause.
const NEGATOR = /(?:\bdo\s+not|\bdon['’]t|\bnever|\bwithout|\bno\s+need\s+to|\bnot\s+to|\bavoid|\bmust\s+not|\bshould\s+not|\bshouldn['’]t|\bcannot|\bcan['’]t|\bwon['’]t)\b/i;
// Up to three words between the verb and its object; none may be a preposition, relative word or conjunction, which starts a different phrase.
const GAP = '(?:\\s+(?!(?:containing|with|holding|for|of|in|from|that|which|about|and|or)\\b)[\\w-]+){0,3}\\s+';
// A credential word that only describes the next noun ("the credentials block", "the token file") is not the object.
const NOT_A_MODIFIER = '(?!\\s+(?:blocks?|sections?|files?|fields?|lines?|folders?|director(?:y|ies)|comments?|columns?|tables?|docs?|pages?|tests?|fixtures?|examples?|options?|parsers?|variables?)\\b)';
const ITEM_NAME = 'claude-code:\\w+';  // an item named in the standard form is a credential object by itself
const ITEM_IN_KEYCHAIN = 'items?\\s+(?:in|from)\\s+the\\s+keychain';
const RENAME_NOUN = `(?:keychain\\s+(?:items?|entry|entries)|${ITEM_IN_KEYCHAIN}|credentials?|secrets?|tokens?|passwords?|loaders?|readers?|service\\s+names?|${ITEM_NAME})\\b${NOT_A_MODIFIER}`;
const RENAME_ACTIVE = new RegExp(`\\b(?:rename|renaming|repoint|repointing)${GAP}${RENAME_NOUN}`, 'i');
const RENAME_PASSIVE = new RegExp(`\\b${RENAME_NOUN}\\s+(?:was|were|is|got|has\\s+been|have\\s+been|being|to\\s+be)\\s+(?:renamed|repointed)\\b`, 'i');
const DELETE_COMMAND = /\bdelete-(?:generic|internet)-password\b/i;
const DELETE_ACTIVE = new RegExp(`\\b(?:delete|deleting|remove|removing)${GAP}(?:keychain\\s+(?:items?|entry|entries)|${ITEM_IN_KEYCHAIN}|credentials?|stored\\s+(?:passwords?|tokens?)|${ITEM_NAME})\\b${NOT_A_MODIFIER}`, 'i');

// True when the clause matches and no negator precedes the match.
function affirmed(clause, ...patterns) {
  return patterns.some(re => {
    const m = re.exec(clause);
    return m !== null && !NEGATOR.test(clause.slice(0, m.index));
  });
}

// The operation and the clause that selected it, or null.
function changeOperation(text) {
  for (const clause of text.split(CLAUSE_BREAK)) {
    if (!clause) continue;
    if (affirmed(clause, RENAME_ACTIVE, RENAME_PASSIVE)) return { operation: 'rename', clause };
    if (affirmed(clause, DELETE_COMMAND, DELETE_ACTIVE)) return { operation: 'delete', clause };
  }
  return null;
}

function signalFor(data) {
  if (!data || typeof data !== 'object') return null;
  const event = data.hook_event_name;
  let text;
  let toolClass = 'request';
  if (event === 'UserPromptSubmit') text = data.prompt;
  else if (event === 'PreToolUse') {
    const tool = data.tool_name;
    if (typeof tool !== 'string' || SOURCE_TOOLS.has(tool.toLowerCase().split('.').pop())
      || ['functions.exec', 'exec'].includes(tool)) return null;
    const gui = /cua|computer|desktop|open_app|launch_app|applescript/i.test(tool);
    toolClass = gui ? 'gui' : 'execution';
    const input = data.tool_input;
    text = typeof input === 'string' ? input : input && typeof input === 'object'
      ? Object.entries(input).filter(([key, value]) => (gui || FIELDS.has(key)) && typeof value === 'string')
        .map(([, value]) => value).join('\n') : null;
    if (tool === 'Bash' && typeof text === 'string' && !/[\r\n]/.test(text)
      && /^(?:rg|grep|cat|head|tail)\s/.test(text) && !/[;&|`()<>]/.test(text)) return null;
  } else return null;
  if (typeof text !== 'string' || Buffer.byteLength(text) > MAX_INPUT) return null;
  text = text.normalize('NFKC').replace(/\p{Cf}/gu, '').replace(/\\ /g, ' ');
  const change = changeOperation(text);
  if (!/keychain|com\.apple\.keychainaccess|security\s+(?:find|add|delete)-(?:generic|internet)-password|stored\s+(?:credentials?|passwords?|tokens?)/i.test(text)) {
    // A `claude-code:NAME` item alone is a credential signal only for a rename or a delete of it, named in the
    // clause that selects the operation; any other text that merely names an item (a commit message, a lint
    // command, a later clause) is not a credential step.
    return change && /claude-code:\w+/i.test(change.clause) ? { event, toolClass, operation: change.operation } : null;
  }
  if (change) return { event, toolClass, operation: change.operation };
  const store = /\b(?:store|save|add-generic-password|add-internet-password)\b/i.test(text);
  const lookup = /\b(?:retrieve|look\s*up|find-generic-password|find-internet-password|stored)\b/i.test(text);
  return { event, toolClass, operation: store && !lookup ? 'store' : lookup && !store ? 'lookup' : 'unknown' };
}

function buildRequest(signal) {
  const allowed = signal.operation === 'store' ? ['keychain_store', 'clarify']
    : signal.operation === 'rename' ? ['keychain_rename', 'clarify']
    : signal.operation === 'delete' ? ['keychain_delete', 'clarify']
    : signal.operation === 'lookup' ? ['service_cli', 'keychain_lookup', 'clarify'] : ['service_cli', 'clarify'];
  const keyMap = Object.fromEntries(allowed.map((id, i) => [`s${i}`, id]));
  const criteria = Object.fromEntries(allowed.map((id, i) => [`s${i}`, catalog.procedures[id]]));
  criteria.none = 'Retain deterministic CLI-first guidance.';
  return { keyMap, request: { model: 'typed-decisions', state: { credentialStep: signal },
    questions: { skill: { type: 'choice', instructions: catalog.question, criteria } } } };
}

function writeReceipt(root, receipt) {
  for (const dir of [root, path.join(root, 'credential-procedure'), path.join(root, 'credential-procedure', 'receipts')]) {
    fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
    const stat = fs.lstatSync(dir);
    if (!stat.isDirectory() || stat.isSymbolicLink() || (stat.mode & 0o077)) throw new Error('private receipt directory required');
  }
  const file = path.join(root, 'credential-procedure', 'receipts', `${crypto.randomUUID()}.json`);
  fs.writeFileSync(file, JSON.stringify(receipt) + '\n', { mode: 0o600, flag: 'wx' });
}

async function run(data, options = {}) {
  const started = performance.now();
  const signal = signalFor(data);
  if (!signal) return null;
  const config = (options.readConfig || readDecisionConfig)('credential-procedure');
  if (config.mode === 'off' || config.deployablePolicy !== POLICY) return null;
  const env = options.env || process.env;
  const claude = Boolean(env.CLAUDE_CODE_ENTRYPOINT);
  const codex = Boolean(env.PLUGIN_ROOT);
  const host = claude === codex ? 'unknown' : claude ? 'claude' : 'codex';
  const mode = host === 'unknown' ? 'shadow' : config.mode;
  const root = options.root || defaultRoot();
  const built = buildRequest(signal);
  let result;
  try {
    result = await (options.call || callChoice)({ endpoint: config.endpoint, model: config.model,
      request: built.request, keyMap: built.keyMap, deadlineAt: started + config.latencyBudgetMs,
      healthCachePath: path.join(root, 'credential-procedure', 'health-cache.json') });
  } catch (_) { result = { status: 'unavailable' }; }
  const allowed = Object.values(built.keyMap);
  const validChoice = result && result.status === 'ok' && allowed.includes(result.choice);
  const fallback = ['store', 'rename', 'delete'].includes(signal.operation) ? 'clarify' : 'service_cli';
  const selected = mode === 'cosign' && validChoice ? result.choice : fallback;
  const status = result && ['ok', 'timeout', 'unavailable', 'invalid', 'identity_failed', 'redirect_refused'].includes(result.status)
    ? result.status : 'invalid';
  try {
    (options.writeReceipt || writeReceipt)(root, {
      schema: 'rhize-credential-workflow-receipt-v1', host, mode, signal, registryRevision: config.registryRevision,
      policySha256: policySha256(POLICY), instrumentSha256: instrumentSha256(POLICY),
      requestSha256: sha256Hex(canonicalJson(built.request)), status,
      modelChoice: validChoice ? result.choice : null, selected: mode === 'cosign' ? selected : null,
      sessionHash: sha256Hex(String(data.session_id || data.thread_id || '')),
      action: mode === 'cosign' ? 'emit_fixed_guidance' : 'observe_only',
    });
    if (!options.call) commitProbeCache(result);
  } catch (_) {
    // Without an audit receipt, retain deterministic guidance rather than a model-selected procedure.
    if (mode !== 'cosign') return null;
    return payload(signal.event, fallback, 'deterministic fallback; receipt unavailable');
  }
  return mode === 'cosign' ? payload(signal.event, selected, validChoice ? 'Laya selection' : 'deterministic fallback') : null;
}

function payload(event, selected, basis) {
  return { hookSpecificOutput: { hookEventName: event, additionalContext:
    `Credential workflow (${basis}): ${selected}. ${catalog.procedures[selected]} `
    + 'Follow rhize-devflow:credential-access. This selects procedure guidance only; existing authorization, OS consent and the credential GUI hard deny remain in force.' } };
}

async function main() {
  const buffer = Buffer.alloc(MAX_INPUT + 1);
  let total = 0;
  while (total < buffer.length) {
    const count = fs.readSync(0, buffer, total, buffer.length - total, null);
    if (!count) break;
    total += count;
  }
  if (total > MAX_INPUT) return;
  const output = await run(JSON.parse(buffer.subarray(0, total).toString('utf8')));
  if (output) process.stdout.write(JSON.stringify(output) + '\n');
}

function entry() {
  return main().catch(() => {
    process.stdout.write(JSON.stringify({ systemMessage: 'Credential workflow selection unavailable; retain CLI-first credential-access guidance and all existing denies.' }) + '\n');
  });
}
if (require.main === module) entry();
module.exports = { signalFor, buildRequest, run, writeReceipt, entry };
