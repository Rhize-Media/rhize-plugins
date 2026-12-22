"""Native Codex session, assignment, delivery, feedback and outcome contracts."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

PLUGIN = Path(__file__).resolve().parents[2] / "rhize-context-manager"
sys.path.insert(0, str(PLUGIN / "scripts"))
import codex_study as study

PROTOCOL = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const crypto = require('node:crypto'), mod = require('./hooks/lib/codex-study');
const router = require('./hooks/skill-router'), common = require('./hooks/lib/skill-study');
const home = require('node:os').homedir(), hash = x => crypto.createHash('sha256').update(x).digest('hex');
const arm = process.argv[1];
let sid;
do { sid = crypto.randomUUID(); } while ((parseInt(hash(mod.STUDY + ':' + sid).slice(0,2),16) < 128) !== (arm === 'control'));
const root = mod.root();
mod.privateDir(root);
const cfg = {study:mod.STUDY,population:'validation',enabled:true,start:'2020-01-01',end:'2099-01-01',
runtime:mod.fingerprints(),index:'2'.repeat(64),modelRevision:'a'.repeat(40),allocation:'sha256-session-50-50',
instrument:require('./hooks/lib/laya-instrument').instrumentSha256(),registryRevision:2,validationSession:sid};
const file = path.join(root,'config.json');
mod.write(file,cfg);
const peer = {...cfg,study:common.STUDY,population:'live'};
assert(mod.compatiblePeer(cfg,peer));
for (const changed of [{index:'other'},{enabled:false},{instrument:'other'},{end:'2098-01-01'}])
  assert(!mod.compatiblePeer(cfg,{...peer,...changed}));
const at = '2026-01-01T00:00:00.000Z';
const data = {session_id:sid,thread_id:sid,prompt:'request',transcript_path:path.join(home,'.codex/sessions/2026/01/01/rollout-date-'+sid+'.jsonl')};
fs.mkdirSync(path.dirname(data.transcript_path),{recursive:true});
const meta = {id:sid,session_id:sid,source:'vscode',originator:'Codex Desktop',thread_source:'user',timestamp:at};
const emit = payload => fs.writeFileSync(data.transcript_path,JSON.stringify({type:'session_meta',payload})+'\n');
const state = {host:'codex',sessionId:sid,prompt:data.prompt,incumbentShown:'skill:x/a',incumbentMessage:'Use A',eligible:true,ts:at};
const start = d => mod.startTurn(d,state,router.readCodexThread);
for(const changed of [{source:'exec'},{originator:'other'},{thread_source:'guardian_review'},{thread_source:'subagent'},
  {thread_source:'automation'},{forked_from_id:sid},{timestamp:'2019-01-01'},{session_id:'other'}]) {
  emit({...meta,...changed});assert.equal(start(data),null);
}
emit(meta);
assert.equal(start({...data,thread_id:'other'}),null);
assert(!fs.existsSync(path.join(root,'sessions')));
const append = payload => fs.appendFileSync(data.transcript_path,JSON.stringify({type:'event_msg',payload})+'\n');
append({type:'task_started',turn_id:'first'});
append({type:'item_completed',turn_id:'first',thread_id:sid,item:{type:'UserMessage',content:[{type:'text',text:'previous'}]}});
append({type:'progress',detail:'x'.repeat(1200000)});
assert.equal(start(data).taskHold,'codex_follow_up');
append({type:'progress',detail:'x'.repeat(1200000)});
assert.equal(start(data).taskHold,'codex_unverified_turn');
append({type:'task_complete',turn_id:'first'});
assert(!start(data).taskHold);
fs.appendFileSync(data.transcript_path,'{"type":');
assert.equal(start(data).taskHold,'codex_unverified_turn');
emit(meta);
append({type:'task_started',turn_id:'new'});
const turn=start(data);
assert(!turn.taskHold);
emit(meta);
assert.equal(turn.arm,arm);
assert.equal(start(data).arm,arm);
const plan={config:{mode:'shadow',registryRevision:2,endpoint:'http://127.0.0.1:8000',model:'typed-decisions'},shortlist:['skill:x/a','skill:x/b']};
const laya={status:'ok',choice:'skill:x/b'};
const record={promptHash:hash(data.prompt),indexSha256:cfg.index,instrumentSha256:cfg.instrument,layaRevision:cfg.modelRevision,laya};
const line=common.prepare(turn,state,plan,laya,record,x=>x);
assert.equal(!!line,arm==='live');
common.delivered(turn,line ? 'Use A\n'+line : 'Use A');
mod.write(file,{...cfg,enabled:false},true);
assert.equal(start(data).outsideSurface,true);
mod.write(file,cfg,true);
console.log(JSON.stringify({data,token:turn.token,at}));
"""


@pytest.mark.parametrize("arm", ["live", "control"])
def test_codex_trial(tmp_path, arm):
    home = tmp_path.resolve()
    root = home / "study"
    env = dict(os.environ, HOME=str(home), RHIZE_SKILL_STUDY_ROOT=str(root))
    env.pop("RHIZE_LAYA_ENDPOINT", None)
    node = subprocess.check_output(["node", "-p", "process.execPath"], text=True).strip()
    native = json.loads(subprocess.check_output([node, "-e", PROTOCOL, arm],
                        env=env, cwd=PLUGIN, text=True, timeout=15))
    path = Path(native["data"]["transcript_path"])
    meta = path.read_bytes()
    sessions = home / ".codex/sessions"
    sid = native["data"]["thread_id"]
    reply = "Laya " + native["token"] + " challenge wrong_choice"

    def rollout(user="request", response=reply, complete=True, follow_up=False):
        events = [dict(type="task_started", turn_id="t"),
                  dict(type="item_completed", turn_id="t", thread_id=sid,
                       item=dict(type="UserMessage", content=[dict(type="text", text=user)]))]
        if follow_up:
            events.append(dict(type="item_completed", turn_id="t", thread_id=sid,
                               item=dict(type="UserMessage", content=[dict(type="text", text="another instruction")])))
        if complete:
            events.append(dict(type="task_complete", turn_id="t", last_agent_message=response))
        path.write_bytes(meta + b"".join((json.dumps(dict(type="event_msg", timestamp=native["at"],
                                                         payload=p))+"\n").encode() for p in events))

    rollout(complete=False)
    assert not study.collect(root, sessions)["pending"]
    rollout(user="another request")
    assert not study.collect(root, sessions)["pending"]
    rollout(follow_up=True)
    assert not study.collect(root, sessions)["pending"]
    assert not list(root.glob("sessions/*/*.stop.json"))
    rollout()
    result = study.collect(root, sessions)
    assert result == study.collect(root, sessions)
    assert result["study"]["arms"][arm]["challenge"] == int(arm == "live")
    assert result["study"]["arms"][arm]["shownAlternatives"] == int(arm == "live")
    assert result["study"]["arms"][arm]["wouldOffer"] == 1
    assert result["study"]["arms"][arm]["outcomesJoined"] == 0
    item, = result["pending"]
    assert set(item) == {"session", "token", "promptHash", "lineHashes"}
    grade = dict(item, result="material_rework", reviewer="independent_verifier",
                 rationale="Final task needed a material correction.", irrelevantInterruptions=1)
    with pytest.raises(ValueError):
        study.collect(root, sessions, dict(grade, lineHashes={}))
    joined = study.collect(root, sessions, grade)
    assert joined["study"]["arms"][arm]["materialRework"] == 1
    assert not joined["pending"] and not joined["study"]["sufficientForIndependentReview"]
    with pytest.raises(ValueError):
        study.collect(root, sessions, dict(grade, result="unsuccessful"))
    (root / "sessions" / item["session"] / "task-review.evidence").write_text("changed")
    with pytest.raises(ValueError):
        study.collect(root, sessions)


def test_packaged_router_and_paired_admin(tmp_path):
    """Exercise real host routing with a deterministic in-process choice and no provider."""
    import uuid
    from datetime import datetime, timezone, timedelta

    home = tmp_path.resolve()
    base = home / ".local/share/rhize"
    td = base / "typed-decisions"
    td.mkdir(parents=True)
    node = subprocess.check_output(["node", "-p", "process.execPath"], text=True).strip()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("RHIZE_", "CLAUDE_", "ECC_"))}
    env.update(HOME=str(home), XDG_DATA_HOME=str(home/".local/share"), RHIZE_TYPED_DECISIONS_ROOT=str(td))
    index = home / ".claude/context-manager"
    index.mkdir(parents=True)
    signals = {"skill:alpha/context-pack": ["context", "git"], "skill:alpha/git-helper": ["git", "rebase"]}
    router = {"extendsBases": {}, "signals": {
        k: [dict(kind="tag", label=v, weight=2) for v in vals] for k, vals in signals.items()}}
    (index/"skill-map.indexes.json").write_text(json.dumps(dict(router=router)))
    (td/"laya-runtime.json").write_text(json.dumps({"revision": "a"*40}))
    at = "2026-01-01T00:00:00Z"
    decision = dict(mode="shadow", pinned=False, since=at, reason="test_setup", policySha256=None,
                    instrumentSha256=None, layaRevision=None, cohortId=None)
    (td/"registry-state.json").write_text(json.dumps(dict(schemaVersion=1, revision=2, updatedAt=at,
                                                         decisions={"skill-fit":decision})))
    (base/"skill-router").mkdir()
    (base/"skill-router/config.json").write_text('{"schemaVersion":1,"enabled":true}')
    fixture = home / "choice.cjs"
    fixture.write_text("require(" + json.dumps(str(PLUGIN/"hooks/lib/laya-client.js")) + """).callChoice = async () => ({
      status:'ok',choice:'skill:alpha/git-helper',probabilities:[0,1,0],latencyMs:10
    });""")

    def run(*args, payload=None):
        return subprocess.run([node, *args], cwd=PLUGIN, input=json.dumps(payload), text=True,
                              capture_output=True, env=env, timeout=15, check=True).stdout

    admin = "scripts/skill_study_admin.js"
    end = (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
    with pytest.raises(subprocess.CalledProcessError):
        run(admin, "--codex", "start", "live", end)
    run(admin, "start", "live", end)
    run(admin, "--codex", "start", "live", end)
    path = home / ".codex/sessions/2026/01/01"
    path.mkdir(parents=True)
    for live in (True, False):
        while True:
            sid = str(uuid.uuid4())
            if (int(study.digest((study.STUDY+":"+sid).encode())[:2], 16) >= 128) == live:
                break
        rollout = path / ("rollout-date-"+sid+".jsonl")
        meta = dict(id=sid, source="cli", thread_source="user", originator="codex_cli_rs",
                    timestamp=datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z"))
        rollout.write_text(json.dumps(dict(type="session_meta",payload=meta))+"\n")
        data = dict(prompt="help me get git and context tooling set up", thread_id=sid,
                    transcript_path=str(rollout), hook_event_name="UserPromptSubmit")
        def invoke():
            out = run("--require", fixture, "hooks/skill-router.js", "--packaged", payload=data)
            return json.loads(out)["hookSpecificOutput"]["additionalContext"]
        header = rollout.read_text()
        def event(kind, **extra):
            payload = dict(type=kind, turn_id="ongoing", thread_id=sid, **extra)
            return json.dumps(dict(type="event_msg", payload=payload, timestamp=meta["timestamp"])) + "\n"
        rollout.write_text(header + event("task_started") + event("item_completed",
                           item=dict(type="UserMessage", content=[dict(type="text", text="earlier")])))
        assert "Laya suggests" not in invoke()
        folder = base / "codex-skill-advice-study-v1/sessions" / study.digest(sid.encode())
        held, = folder.glob("*.turn.json")
        excluded = json.loads(held.read_bytes())
        assert excluded["hold"] == "codex_follow_up" and not excluded["eligible"]
        assert excluded["record"] is None
        assert not list(folder.glob("*.delivered.json"))
        rollout.write_text(rollout.read_text() + event("task_complete"))
        message = invoke()
        assert "alpha:context-pack" in message
        assert ("Laya suggests" in message) == live
        if live:
            live_data = data
    assert not (td/"skill-fit/records").exists()
    root = base/"codex-skill-advice-study-v1"
    assert study.report(root)["arms"]["live"]["shownAlternatives"] == 1
    assert study.report(root)["arms"]["control"]["shownAlternatives"] == 0
    run(admin, "stop")
    data = live_data
    assert "Laya suggests" not in invoke()
    assert not (td/"skill-fit/records").exists()
    run(admin, "--codex", "stop")
    output = subprocess.check_output([sys.executable, "scripts/codex_study.py"], cwd=PLUGIN,
                                     env=env, text=True, timeout=15)
    assert json.loads(output)["study"]["enabled"] is False
