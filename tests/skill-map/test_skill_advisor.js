'use strict';
// Pure comparisons and an ephemeral, isolated loopback protocol fixture.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const advisor = require('../../rhize-context-manager/scripts/skill_advisor');
const graph = require('../../generated/skill-map.static.json');
const { router } = require('../../generated/skill-map.indexes.json');
const map = advisor.compile(graph, router);
const ids = [...map.nodes.keys()];
const all = new Set(ids);
const base = 'skill:rhize-devflow/sanity-development';
const seo = 'skill:seo-aeo-geo/nextjs-sanity-seo';
const input = { task: 'seo for our nextjs sanity cms development site', expected: seo, source: 'direct',
  reviewed: true, routed: false, excluded: [] };
const batch = { version: advisor.VERSION, graph: map.graph, index: map.index,
  available: { claude: ids, codex: ids }, cases: [input] };
const plan = changes => advisor.prepare(map, all, { ...input, ...changes });

async function test() {
  const p = plan({});
  assert.equal(p.incumbent, base);
  assert(!Object.values(p.keyMap).includes(base));
  assert(Object.values(p.keyMap).includes(seo));
  assert.equal(p.plain.questions.skill.criteria.none, p.annotated.questions.skill.criteria.none);
  assert.deepEqual(p.plain.state, p.annotated.state);
  const clean = structuredClone(p.annotated);
  for (const [key, label] of Object.entries(p.relations)) {
    assert.equal(clean.questions.skill.criteria[key], p.plain.questions.skill.criteria[key] + ' [' + label + ']');
    clean.questions.skill.criteria[key] = p.plain.questions.skill.criteria[key];
  }
  assert.deepEqual(clean, p.plain);
  assert.equal(map.labels.get(base + '>' + seo).size, 1);
  assert.deepEqual(map.labels.get(seo + '>' + base), map.labels.get(base + '>' + seo));
  assert(Object.values(plan({ task: 'clip this web page to markdown for obsidian' }).relations)
    .some(x => x.includes('specializes')));
  assert(map.labels.has('skill:rhize-devflow/dev-flow-foundations>skill:rhize-devflow/frontend-development'));
  assert(!map.labels.has('external:frontend-gsap>skill:rhize-devflow/frontend-development'));
  assert(map.labels.has('skill:obsidian-second-brain/obsidian-markdown>skill:seo-aeo-geo/content-seo'));
  assert(!map.labels.has('skill:rhize-outreach/review-outreach-package>skill:rhize-outreach/review-outreach-email'));
  assert(map.retired.has('skill:rhize-context-manager/graphiti-memory'));
  assert.throws(() => advisor.compile(graph, { ...router, extendsBases: {} }), /lineage/);
  assert.throws(() => advisor.compile(graph, { ...router, signals: {} }), /skill mismatch/);
  for (const task of ['<wake>seo', '<relay>seo', 'x'.repeat(1201), '', '   ']) {
    assert.equal(plan({ task }).hold, 'task_context');
  }
  assert.equal(plan({ reviewed: false }).hold, 'task_context');
  assert.equal(plan({ routed: true }).hold, 'task_context');
  assert.equal(plan({ source: 'relay' }).hold, 'task_context');
  assert.equal(plan({ task: 'Use sanity-development to inspect the schema' }).hold, 'explicit');
  assert.equal(plan({ task: 'Change the schema, do not use nextjs-sanity-seo' }).hold, 'explicit');
  assert.equal(plan({ excluded: [seo] }).hold, 'no_relation_contrast');
  assert.equal(plan({ excluded: [base] }).hold, 'incumbent_unavailable');
  assert.equal(plan({ excluded: ['unknown'] }).hold, 'exclusions');
  const oneHost = await advisor.compare(map, { ...batch,
    available: { claude: ids, codex: ids.filter(x => x !== 'external:sanity-plugin') } });
  assert.equal(oneHost.hostCoverage.claude.eligible, 1);
  assert.equal(oneHost.hostCoverage.codex.incumbent_unavailable, 1);
  assert.equal(oneHost.held.incumbent_unavailable, 1);
  await assert.rejects(advisor.compare(map, { ...batch, index: 'changed' }), /unbound/);
  await assert.rejects(advisor.compare(map, { ...batch, graph: 'changed' }), /unbound/);
  await assert.rejects(advisor.compare(map, { ...batch, cases: [input, input] }), /duplicate/);
  for (const expected of [base, 'skill:unknown/typo']) {
    await assert.rejects(advisor.compare(map, { ...batch, cases: [{ ...input, expected }] }), /known alternative/);
  }
  const miss = await advisor.compare(map, { ...batch, cases: [
    { ...input, expected: 'skill:obsidian-second-brain/obsidian-markdown' }] });
  assert.equal(miss.held.expected_unavailable, 1);
  const unequal = await advisor.compare(map, { ...batch, available: {
    claude: ids, codex: [base, seo, 'external:sanity-plugin'] } });
  assert.equal(unequal.hostCoverage.codex.eligible, 1);
  assert.equal(unequal.held.host_menu_mismatch, 1);
  const missing = await advisor.compare(map, { ...batch, cases: [{}, { task: false }] });
  assert.equal(missing.held.task_context, 2);
  await assert.rejects(advisor.compare(map, { ...batch, cases: [input,
    { ...input, task: '  ' + input.task.toUpperCase() + '  ' }] }), /duplicate/);
  assert.equal(plan({ task: 'For this schema please load the nextjs-sanity-seo skill' }).hold, 'explicit');
  assert.equal(plan({ task: input.task + ' without the SEO helper' }).hold, 'explicit');
  assert.equal(plan({ task: 'hmm' }).hold, 'no_route');
  const tiny = new Set([base, seo, 'external:sanity-plugin']);
  assert.equal(advisor.prepare({ ...map, retired: new Set([seo]) }, tiny, input).hold, 'no_alternative');
  const cycle = new Map([[base, [seo]], [seo, [base]]]);
  assert(advisor.prepare({ ...map, requires: cycle }, tiny, input).plain);
  const bad = new Map(map.nodes).set(seo, { description: 1 });
  assert.equal(advisor.prepare({ ...map, nodes: bad }, tiny, input).hold, 'invalid_candidate');
  for (const url of ['http://127.0.0.1:8000', 'http://[::1]:08000', 'https://example.com']) {
    await assert.rejects(advisor.compare(map, batch, url), /dedicated/);
  }

  const script = require.resolve('../../rhize-context-manager/scripts/skill_advisor');
  const files = [script, require.resolve('../../generated/skill-map.static.json'),
    require.resolve('../../generated/skill-map.indexes.json')];
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'advisor-test-'));
  try {
    const file = path.join(home, 'input.json');
    fs.writeFileSync(file, JSON.stringify(batch));
    const result = spawnSync(process.execPath, [...files, file],
    { env: { HOME: home, XDG_DATA_HOME: home }, encoding: 'utf8', timeout: 5000 });
    assert.equal(result.status, 0, result.stderr);
    assert.deepEqual(JSON.parse(result.stdout), await advisor.compare(map, batch));
    assert(!result.stdout.includes(input.task));
    assert.deepEqual(fs.readdirSync(home), ['input.json']);
  } finally {
    fs.rmSync(home, { recursive: true, force: true });
  }

  let posts = 0;
  let fail = false;
  const server = http.createServer((req, res) => {
    if (req.url === '/health') return res.end(JSON.stringify({ loaded: ['typed-decisions'] }));
    assert.equal(req.url, '/v1/systemone');
    posts++;
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', () => {
      if (fail) return res.end('{}');
      const request = JSON.parse(body);
      const annotated = JSON.stringify(request) === JSON.stringify(p.annotated);
      assert.deepEqual(request, annotated ? p.annotated : p.plain);
      const choice = annotated ? Object.keys(p.keyMap).find(k => p.keyMap[k] === seo) : 'none';
      const probabilities = Object.fromEntries(Object.keys(request.questions.skill.criteria).map(k => [k, +(k === choice)]));
      res.end(JSON.stringify({ routing: { model: request.model },
        answers: { skill: { type: 'choice', choice, probabilities } } }));
    });
  });
  const isolated = fs.mkdtempSync(path.join(os.tmpdir(), 'advisor-score-'));
  const oldHome = process.env.HOME, oldEndpoint = process.env.RHIZE_LAYA_ENDPOINT;
  process.env.HOME = isolated;
  await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
  try {
    const endpoint = 'http://127.0.0.1:' + server.address().port;
    process.env.RHIZE_LAYA_ENDPOINT = endpoint;
    await assert.rejects(advisor.compare(map, batch, endpoint), /dedicated/);
    delete process.env.RHIZE_LAYA_ENDPOINT;
    for (const study of ['skill-study', 'codex-study']) {
      const root = require('../../rhize-context-manager/hooks/lib/' + study).productionRoot();
      assert(root.startsWith(isolated + path.sep));
      fs.mkdirSync(root, { recursive: true });
      const config = path.join(root, 'config.json');
      fs.writeFileSync(config, JSON.stringify({ enabled: true, end: '2099-01-01T00:00:00Z' }));
      await assert.rejects(advisor.compare(map, batch, endpoint), /study still open/);
      assert.equal(posts, 0);
      fs.writeFileSync(config, JSON.stringify({ enabled: false }));
    }
    fs.rmSync(path.join(isolated, '.local'), { recursive: true });
    const report = await advisor.compare(map, batch, endpoint);
    assert.equal(report.paired, 1);
    assert.equal(report.annotatedOnlyCorrect, 1);
    assert.equal(report.cases[0].answers.plain.choice, 'none');
    assert.equal(posts, 2);
    fail = true;
    const invalid = await advisor.compare(map, batch, endpoint);
    assert.equal(invalid.incomplete, 1);
    assert.equal(invalid.labeledPairs, 0);
    assert.equal(posts, 3);
    const file = path.join(isolated, 'input.json');
    fs.writeFileSync(file, JSON.stringify(batch));
    const run = require('node:util').promisify(require('node:child_process').execFile);
    await assert.rejects(run(process.execPath, [...files, file, '--score', endpoint],
      { env: { HOME: isolated, XDG_DATA_HOME: isolated }, timeout: 5000 }), err => {
      assert.equal(err.code, 2);
      assert.equal(JSON.parse(err.stdout).incomplete, 1);
      assert(!err.stdout.includes(input.task));
      return true;
    });
    assert.deepEqual(fs.readdirSync(isolated), ['input.json']);
  } finally {
    server.close();
    if (oldHome === undefined) delete process.env.HOME;
    else process.env.HOME = oldHome;
    if (oldEndpoint !== undefined) process.env.RHIZE_LAYA_ENDPOINT = oldEndpoint;
    fs.rmSync(isolated, { recursive: true, force: true });
  }
}
test().then(() => console.log('PASS isolated advisor comparison')).catch(e => { console.error(e); process.exitCode = 1; });
