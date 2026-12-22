"""Exercise the same hook entry points as Claude, with a private validation store."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "rhize-context-manager"
LIB = PLUGIN / "hooks/lib/skill-study.js"
REPORT = PLUGIN / "scripts/skill_study_report.py"
spec = importlib.util.spec_from_file_location("study_report", REPORT)
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


@pytest.mark.parametrize("surface", ["validation", "desktop"])
def test_native_hook_protocol(tmp_path, surface):
    script = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const crypto = require('node:crypto'), mod = require(process.argv[1]);
const root = process.argv[2], mode = process.argv[3], hash = x => crypto.createHash('sha256').update(x).digest('hex');
process.env.RHIZE_SKILL_STUDY_ROOT = root;
process.env.CLAUDE_CONFIG_DIR = path.join(root, 'claude');
let sid;
do { sid = crypto.randomUUID(); } while ((parseInt(hash(mod.STUDY + ':' + sid).slice(0,2),16) < 128) !== (mode === 'control'));
const data = {session_id:sid,source:'startup',transcript_path:path.join(process.env.CLAUDE_CONFIG_DIR,'projects','one',sid + '.jsonl'),prompt:'sample'};
mod.privateDir(root);
const cfg = {study:mod.STUDY,population:'validation',enabled:true,start:'2020-01-01',end:'2099-01-01',
runtime:mod.fingerprints(),index:'2'.repeat(64),modelRevision:'a'.repeat(40),instrument:require(path.join(path.dirname(process.argv[1]),'laya-instrument')).instrumentSha256(),registryRevision:2,validationSession:sid};
mod.write(path.join(root,'config.json'),cfg);
if (process.argv[4] === 'desktop') {
  data.cwd = root;
  process.env.CLAUDE_CODE_ENTRYPOINT = 'claude-desktop';
  const host = require(path.join(path.dirname(process.argv[1]), 'study-host'));
  host.desktopProcess = () => ({pid: 321, birth: 'Mon Nov 30 18:52:55 2026'});
  const registrations = path.join(process.env.CLAUDE_CONFIG_DIR,'sessions');
  fs.mkdirSync(registrations,{recursive:true});
  const native = {pid:321,procStart:'Mon Nov 30 18:52:55 2026',sessionId:sid,entrypoint:'claude-desktop',kind:'interactive',cwd:root,version:'2.1.331'};
  const file = path.join(registrations,'321.json');
  const check = changes => {
    fs.writeFileSync(file,JSON.stringify({...native,...changes}),{mode:0o600});
    return host.desktopRegistration(host.desktopProcess(),sid,host.projectHash(root));
  };
  assert.equal(check({kind:'background'}),false);
  assert.equal(check({sessionId:crypto.randomUUID()}),false);
  assert.equal(check({entrypoint:'sdk-cli'}),false);
  assert.equal(check({procStart:'Mon Nov 30 18:51:55 2026'}),false);
  assert.equal(check({cwd:process.cwd()}),false);
  assert.equal(check({}),native.version);
  if (mode === 'live') fs.unlinkSync(file);
  mod.enroll({...data,source:'resume'});
  assert.equal(mod.startTurn(data),null);
  mod.enroll({...data,cwd:path.join(require('node:os').homedir(),'.local/share/ecc-homunculus')});
  assert.equal(mod.startTurn(data),null);
  mod.enroll({...data,agent_id:'child'});assert.equal(mod.startTurn(data),null);
  mod.enroll(data);
  if (mode === 'live') check({});
}

if (process.argv[4] !== 'desktop') {
  mod.enroll({...data,source:'resume'});assert.equal(mod.startTurn(data),null);
  mod.enroll({...data,thread_id:'codex'});assert.equal(mod.startTurn(data),null);
  mod.enroll(data);
}
const state = {sessionId:sid,incumbentShown:'skill:x/a',incumbentMessage:'Use A',eligible:true,ts:'2026-11-28T01:00:00Z'};
const plan = {config:{mode:'shadow',registryRevision:2,endpoint:'http://127.0.0.1:8000',model:'typed-decisions'},shortlist:['skill:x/a','skill:x/b']};
const laya = {choice:'skill:x/b',status:'ok'}, rec = {indexSha256:cfg.index,layaRevision:cfg.modelRevision,instrumentSha256:cfg.instrument,promptHash:hash(data.prompt),laya,shortlist:plan.shortlist};
function turnWith(p=plan,r=rec,response=laya) {
 const t = mod.startTurn(data);
 const msg = mod.prepare(t,state,p,response,r,s=>s);
 mod.delivered(t,msg ? state.incumbentMessage + '\n' + msg : state.incumbentMessage);
 return [t,msg];
}
for (const fields of [{prompt:' <relay source="desktop">task</relay>'}, {prompt:'<wake>task</wake>'},
                      {prompt:'system event',isMeta:true}]) {
 const meta = mod.startTurn({...data,...fields});
 const line = mod.prepare(meta,state,plan,laya,{...rec,promptHash:hash(fields.prompt)},s=>s);
 assert.equal(line,null);
 mod.delivered(meta,'Use A');
 mod.stop(data);
 const held = JSON.parse(fs.readFileSync(path.join(meta.dir,meta.token+'.turn.json')));
 assert.equal(held.hold,'claude_metadata');
 assert.equal(held.eligible,false);
 assert(!fs.existsSync(path.join(meta.dir,meta.token+'.stop.json')));
}
let [t,msg] = turnWith();
assert.equal(!!msg,mode==='live');
const reply = (token,choice,reason) => ({...data,last_assistant_message:'answer\nLaya '+token+' '+choice+' '+reason});
mod.stop(reply('0'.repeat(32),'neither','wrong_question'));
assert.equal(fs.existsSync(path.join(t.dir,t.token+'.feedback.json')),false);
if (mode==='live') {
 fs.mkdirSync(path.dirname(data.transcript_path),{recursive:true});
 fs.writeFileSync(data.transcript_path,[
   {type:'user',sessionId:sid,message:{content:'sample'}},
   {type:'attachment',sessionId:sid,attachment:{type:'hook_success',content:'x'.repeat(1024*1024)}},
   {type:'attachment',sessionId:sid,attachment:{type:'hook_additional_context',hookEvent:'UserPromptSubmit',content:['Use A\n'+msg]}}
 ].map(JSON.stringify).join('\n')+'\n');
 mod.stop(reply(t.token,'neither','wrong_question'));
 mod.stop(reply(t.token,'neither','wrong_question'));
 mod.stop(reply(t.token,'challenge','missing_candidate'));
 assert.equal(JSON.parse(fs.readFileSync(path.join(t.dir,t.token+'.feedback.json'))).response,'neither');
 assert.ok(fs.existsSync(path.join(t.dir,t.token+'.conflict.json')));
}
if(mode === 'live') {
 fs.appendFileSync(data.transcript_path,JSON.stringify({type:'user',sessionId:sid,message:{content:'a later task'}})+'\n');
 mod.stop(reply(t.token,'follow','fit'));
 assert.ok(fs.existsSync(path.join(t.dir,t.token+'.unverified.json')));
}
const old=t.token;
[t,msg]=turnWith({...plan,config:{...plan.config,pinned:true}});assert.equal(msg,null);
mod.stop(reply(old,'follow','fit'));assert.equal(fs.existsSync(path.join(t.dir,t.token+'.feedback.json')),false);
[t,msg]=turnWith(plan,{...rec,indexSha256:'9'.repeat(64)});assert.equal(msg,null);
[t,msg]=turnWith(plan,{...rec,laya:{status:'timeout'}},{status:'timeout'});assert.equal(msg,null);
[t,msg]=turnWith();
mod.invoked({...data,tool_name:'Skill',tool_use_id:'id',tool_input:{skill:'x:b'}});
mod.stop({...data,last_assistant_message:'no response'});
const cfgFile=path.join(root,'config.json');
mod.write(cfgFile,{...cfg,enabled:false},true);
const retired=mod.startTurn(data);assert.ok(retired && !retired.cfg);
assert.equal(mod.prepare(retired,state,plan,laya,rec,s=>s),null);
console.log(t.dir);
"""
    for arm in ("control", "live"):
        root = tmp_path / arm
        out = subprocess.check_output(["node", "-e", script, str(LIB), str(root), arm, surface], text=True).strip()
        report = study.report(root)
        stats = report["arms"][arm]
        assert report["bySurface"][surface][arm]["feedback"] == stats["feedback"]
        assert report["bySurface"][surface][arm]["assignedSessions"] == 1
        assert stats["assignedSessions"] == 1 and stats["eligibleTurns"] == 6
        assert stats["nativeSkillCalls"] == 1 and stats["outcomesJoined"] == 0
        assert stats["missingTaskOutcomes"] == 1 and stats["interruptionsPerReviewedCompletedTask"] is None
        assert stats["shownAlternatives"] == (2 if arm == "live" else 0)
        assert stats["feedback"] == stats["neither"] == stats["noResponse"] == int(arm == "live")
        session = Path(out)
        turn = study.first_eligible(sorted((study.load(p) for p in session.glob("*.turn.json")),
                                           key=lambda t: (t["at"], t["token"])))
        evidence = b"Independent fixture review."
        (session / "task-review.evidence").write_bytes(evidence)
        packet = {"schema": "claude-skill-task-review-v1", "session": session.name, "token": turn["token"],
                  "promptHash": turn["promptHash"], "basis": "independent_verifier",
                  "result": "accepted_without_rework", "irrelevantInterruptions": 1,
                  "evidenceSha256": hashlib.sha256(evidence).hexdigest()}
        (session / "task-review.json").write_text(json.dumps(packet))
        assert study.report(root)["arms"][arm]["acceptedWithoutRework"] == 1
        (session / "task-review.evidence").write_bytes(b"changed")
        with pytest.raises(ValueError, match="evidence"):
            study.report(root)


def test_desktop_admission_at_first_prompt(tmp_path):
    """Use the live enrollment protocol with a temporary HOME and no model call."""
    script = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const crypto = require('node:crypto');
process.env.HOME = process.argv[2];
delete process.env.RHIZE_SKILL_STUDY_ROOT;
process.env.CLAUDE_CONFIG_DIR = path.join(process.env.HOME, '.claude');
const mod = require(process.argv[1]), lib = path.dirname(process.argv[1]);
const host = require(path.join(lib,'study-host')), root = mod.productionRoot();
mod.privateDir(root);
mod.write(path.join(root,'config.json'),{study:mod.STUDY,population:'live',enabled:true,
  start:'2020-01-01',end:'2099-01-01',runtime:mod.fingerprints(),index:'2'.repeat(64),
  modelRevision:'a'.repeat(40),registryRevision:2,instrument:require(path.join(lib,'laya-instrument')).instrumentSha256()});
const sid = crypto.randomUUID(), project=process.env.HOME;
const data={source:'startup',cwd:project,session_id:sid,transcript_path:path.join(process.env.CLAUDE_CONFIG_DIR,'projects','surface',sid+'.jsonl')};
const sessionHash=crypto.createHash('sha256').update(sid).digest('hex');
const dir=path.join(root,'sessions',sessionHash);
host.desktopProcess=()=>({pid:12,birth:'one'});
host.desktopRegistration=()=>null;
process.env.CLAUDE_CODE_ENTRYPOINT='claude-desktop';
mod.enroll({...data,source:'resume'});
assert.equal(mod.startTurn(data),null);
mod.enroll(data);
assert.ok(!fs.existsSync(path.join(dir,'assignment.json')));
assert.equal(mod.startTurn(data),null);
host.desktopRegistration=()=>'2.1.331';
assert.equal(mod.startTurn(data),null);
assert.equal(JSON.parse(fs.readFileSync(path.join(dir,'desktop-admission.json'))).reason,'registration_unverified');
process.env.CLAUDE_CODE_ENTRYPOINT='sdk-cli';
mod.enroll(data);assert.equal(mod.startTurn(data),null);
const cliId=crypto.randomUUID(), cli={...data,session_id:cliId,transcript_path:data.transcript_path.replace(sid,cliId)};
process.env.CLAUDE_CODE_ENTRYPOINT='cli';mod.enroll(cli);
const turn=mod.startTurn(cli);assert.ok(turn.cfg);
process.env.CLAUDE_CODE_ENTRYPOINT='claude-desktop';const held=mod.startTurn(cli);assert.ok(held.outsideSurface);
assert.equal(mod.prepare(held),null);mod.delivered(held,'');
assert.notEqual(JSON.parse(fs.readFileSync(path.join(turn.dir,'current.json'))).token,turn.token);
const legacyId=crypto.randomUUID(), hash=crypto.createHash('sha256').update(legacyId).digest('hex');
const old=path.join(process.env.HOME,'.local/share/rhize/skill-advice-study/sessions',hash);
fs.mkdirSync(old,{recursive:true});fs.writeFileSync(path.join(old,'assignment.json'),'original');
process.env.CLAUDE_CODE_ENTRYPOINT='cli';
mod.enroll({...cli,session_id:legacyId,transcript_path:data.transcript_path.replace(sid,legacyId)});
assert.ok(!fs.existsSync(path.join(root,'sessions',hash)));assert.equal(fs.readFileSync(path.join(old,'assignment.json'),'utf8'),'original');
"""
    subprocess.run(["node", "-e", script, str(LIB), str(tmp_path)], check=True)
