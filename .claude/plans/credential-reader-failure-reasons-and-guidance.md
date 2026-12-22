Discovery query: rg -n "find-generic-password|add-generic-password|keychain_service|keychainService|monitor_credential_unavailable|keychain_credentials_unavailable" --glob '!docs/release/**' --glob '!generated/**' .

# Credential readers: clear failure reasons, and guidance for changing a credential name

Impact map (rhize-devflow:impact-map). Asked by the maintainer on 2026-12-14 (go on the full
Keychain guardrail build). This repository is public: nothing here names a client, a private
account or a private path, and no private inventory is copied in.
Structural discovery used `rg` plus targeted reads: CodeGraph is not installed in the cloud
container where this map was written.

## Current behavior and evidence

- (evidence) `rhize-context-manager/scripts/context_doctor_monitor.py:24-27`: the Sentry DSN is
  read with `security find-generic-password -s <keychain_service> -w` (3 s timeout). Any nonzero
  exit returns `{'status':'failed','reason':'monitor_credential_unavailable'}`; a `security`
  timeout falls into the generic handler and returns `monitor_delivery_failed`. The exit code is
  never inspected, so "the item does not exist under this name" (exit 44) cannot be told from a
  locked or denied Keychain. A renamed item went unnoticed for four weeks this way.
- (evidence) `rhize-context-manager/docs/context-doctor.md:62-65` says a Keychain lookup failure
  "proves unavailable access in that execution context, not that the credential was deleted or
  expired". That is wrong for exit 44.
- (evidence) `perplexity-research/scripts/perplexity_research.py:234-240` raises
  `BridgeError("keychain_credentials_unavailable")` for every nonzero exit.
- (evidence) `rhize-context-manager/hooks/credential-workflow.js` selects a procedure from
  `catalog/credential-workflows.json` (`service_cli`, `keychain_lookup`, `keychain_store`,
  `clarify`) for store and lookup prompts. A rename or a delete of an item has no procedure.
- (evidence) `rhize-devflow/skills/credential-access/SKILL.md` steps 1-4 cover lookup only.
  `rhize-devflow/docs/impact-map-reference.md:117-118` lists "credentials" under external effects
  with no rule. `rhize-devflow/commands/review.md` has an "Optional Skylos input" section (93-100),
  the pattern for an optional external advisory check.
- (evidence) Docs that teach storing a secret with the value on the command line or with a bare
  prompt and no caveat: `obsidian-second-brain/README.md:223`, `obsidian-second-brain/GUIDE.md:386`,
  `seo-aeo-geo/README.md:26-27`, `seo-aeo-geo/GUIDE.md:265`, `docs/mcp-secret-launcher.md:129`,
  `rhize-ops/README.md:303-304` (inline value through the clipboard and as a literal), the hint in
  both copies of `scripts/mcp-secret-launcher.sh:105`, `rhize-ops/scripts/jira_attach.py:48`, and
  root `README.md:62-66` (plaintext `export` lines in `~/.zshrc`).
- (evidence) `security` exit codes are the low byte of the OSStatus: 44 item not found (-25300),
  36 interaction not allowed (-25308), 51 authorization failed (-25293), 128 user cancelled.
  44 was confirmed on macOS on 2026-12-14; the others are derived, not observed.

## Intended semantic delta

1. `context_doctor_monitor.check_in`: map the `security` result to a reason and add the service
   name for credential reasons: exit 44 -> `monitor_credential_missing`; 36 ->
   `monitor_credential_locked`; 51 or 128 -> `monitor_credential_denied`; a `security` timeout ->
   `monitor_credential_timeout`; any other nonzero -> `monitor_credential_unavailable` (unchanged).
   The failed result gains `'service': <configured keychain_service>` for these five reasons (a
   name from private config, never a value). Console and report lines that print the reason show
   it as `reason (service)` where they print the reason today. `monitor_delivery_failed` keeps its
   meaning for transport errors. The doc paragraph is corrected: exit 44 means no item has that
   name (renamed or deleted: fix the name in the monitor config); the other reasons mean access
   was unavailable in that context.
2. `perplexity_research.cookies_from_keychain`: exit 44 raises
   `BridgeError("keychain_credentials_missing")`; every other failure keeps
   `keychain_credentials_unavailable`. Where the bridge reports the error to the user it names the
   configured service for the missing case. The default service name is not changed.
3. `catalog/credential-workflows.json` gains `keychain_rename` and `keychain_delete` procedures,
   and `credential-workflow.js` selects them for rename and delete prompts or commands
   (`rename`, `repoint`, `delete-generic-password`, "delete|remove ... keychain item|credential").
   Text of both: list every reader before the change (with the machine's credential impact
   command when one is installed, for example `kc-lint impact NAME`), repoint each reader,
   verify through the reader's own lookup, and delete the old item only through the guarded
   delete command when one is installed (`kc-put --delete-old OLD --verify VAR`), never a raw
   `security delete-generic-password`; a failed verification leaves both items in place.
4. `credential-access` skill: step 2 gains one sentence, and a short section "Changing a
   credential name" states the same rule (readers include config files outside repositories and
   installed copies). Description and router phrases are not changed.
5. `impact-map-reference.md`: under "External and operational effects" and "Common Failure
   Modes", a rule that a change to a credential name, a loader function or a config field that
   holds a Keychain service name pastes the impact command's output (or, without the command, the
   list of roots searched and the ones not searched) into the map.
6. `commands/review.md`: an "Optional credential-reader check" section after the Skylos one:
   when the diff touches Keychain reader syntax and `kc-lint` is installed, run
   `kc-lint scan --repo-only <root>` (read-only) and treat its findings as advisory input.
7. Docs listed above: the store instruction becomes the interactive prompt form run by a person
   in a terminal (`security add-generic-password -a "$USER" -s "claude-code:VAR" -l "VAR" -U -w`,
   type the value at the prompt), with three caveats: never put the value on the command line,
   never run it from a script or an agent shell (a non-interactive shell stores an empty secret),
   and the prompt truncates a value over 128 bytes (for a long value pipe it to a tool that
   writes through `security -i` stdin, such as `kc-put VAR` where installed). The two shim copies
   stay byte-identical. `jira_attach.py`'s hint and its test change together. Root `README.md`
   points to the seo-aeo-geo Keychain setup instead of `export` lines.
8. Versions through `scripts/bump_version.py` (minor: rhize-context-manager, rhize-devflow;
   patch: perplexity-research, obsidian-second-brain, seo-aeo-geo, rhize-ops), each plugin's
   README, GUIDE and CHANGELOG, and the generated docs re-rendered.

## Invariants and must-not-change boundaries

- No secret value in any output; the doctor's report stays secret-free; test
  `test_monitor_failure_is_visible_and_secret_free` keeps passing.
- `monitor_credential_unavailable` and `monitor_delivery_failed` stay valid reason strings.
- The monitor config schema (exactly four keys) and the check-in transport are unchanged.
- The credential hook stays guidance only (no new deny), keeps its policy gate, and its existing
  four procedures keep their text and selection.
- perplexity-research keeps its default service name and its write path.
- Public repository: no client name, no private path, no private inventory.
- Version files change only through `bump_version.py`; `docs/README.md`'s SKILL-MAP block only
  through `render_skill_map_docs.py`.

## Current structural touchpoints

- `rhize-context-manager/scripts/context_doctor_monitor.py`, `context_doctor.py` (lines that print
  the reason), `docs/context-doctor.md`, `README.md`, `GUIDE.md`, `CHANGELOG.md`,
  `hooks/credential-workflow.js`, `catalog/credential-workflows.json`,
  `docs/workflow-selection.md`; tests `tests/rhize-context-manager/test_context_doctor.py`,
  `test_credential_workflow.py`, `tests/skill-map/test_credential_workflow.js`,
  `test_router_parity.js`.
- `perplexity-research/scripts/perplexity_research.py`, docs (`perplexity-research/docs/perplexity-local-bridge.md`, README, GUIDE), tests
  `tests/perplexity-research/test_bridge.py`.
- `rhize-devflow/skills/credential-access/SKILL.md`, `docs/impact-map-reference.md`,
  `commands/review.md`; tests `tests/rhize-devflow/test_impact_map_contract.py`.
- The seven doc locations and two shim copies in delta 7; `tests/config-lint/test_shared_shims.py`;
  `tests/rhize-ops/test_jira_attach.py`.
- `docs/release/astra-description-screening.json` holds a sha256 of the monitor script: update it
  only if a test or validator requires it.

## Planned additions and deletions

- Add: two catalog procedures; tests for exits 44, 36, 51, a timeout and the unchanged default in
  the doctor monitor; a test for the perplexity missing reason; hook tests for rename and delete.
- Change: the files above. Delete: nothing.

## External and operational effects

- `context_doctor_monitor.py` and `tests/rhize-context-manager/test_context_doctor.py` are pinned
  by sha256 in claude-routines `scheduled/context-doctor-release.json`. That pin must move to this
  change's bytes in the same deploy, or the weekly doctor refuses to run
  (`release_digest_mismatch`). The orchestrating session updates the pin.
- Installed plugin copies change only when the plugins are updated on each machine.
- No behaviour change for a user whose lookups succeed.

## Acceptance tests

- `python3 -m pytest tests/rhize-context-manager tests/rhize-devflow tests/config-lint
  tests/perplexity-research tests/rhize-ops tests/skill-map -q`
- `python3 tests/rhize-devflow/test_impact_map_contract.py`
- `python3 scripts/validate_plugin_configs.py`, `python3 scripts/validate_skill_map.py --check-stale`,
  `python3 rhize-core/scripts/setup_artifacts.py --check`,
  `python3 scripts/render_skill_map_docs.py` twice (second run prints "No changes"),
  `python3 scripts/bump_version.py --check --since origin/main`.
- New unit tests listed under additions pass; a baseline run of the same commands before any edit
  records failures that are not caused by this change.

## Explicitly unaffected paths

- `rhize-devflow/scripts/credential_guard.py` and its hook; `mcp-secret-launcher.sh` behaviour
  (only its hint text changes); rhize-tasks; rhize-core; procedural-memory plugin; skill
  descriptions and router phrases; `.github/workflows/`.

## Unknowns and confidence

- Whether the hook's decision policy id must change when procedures are added is read from the
  code and tests during implementation.
- Exit codes 36, 51 and 128 are derived from OSStatus values, not observed. An unexpected code
  keeps the old reason, so a wrong mapping cannot hide a failure.
- CodeGraph unavailable in the cloud container; discovery by `rg`.

Deviations:
- perplexity-research has no central place that turns BridgeError codes into user text (three sites
  print `str(exc)`), so the service is not named in code; the code names the case and the docs say
  the configured service is the item to check.
- The hook policy id `credential-cli-v1` is unchanged: its instrument hash is computed from the
  catalog at runtime, so an operator activation bound to the earlier catalog reads as shadow until it
  is set again (documented in `docs/workflow-selection.md`).
- Hook selection adds two operation classes (`rename`, `delete`) and extends the gate pattern with
  `delete-generic-password`. Rename and delete take precedence over store/lookup when both words
  appear.
- Review change (main session, 2026-12-15): the gate does NOT match delete/remove near "credential"
  by itself. That wording appears in unrelated work (a fetch option, a config key), and the hook
  sees every prompt and command. A text must still name the Keychain, a stored credential or a
  `security` password command before the delete/remove wording classifies it as `delete`.
- `docs/release/astra-description-screening.json` still holds the old monitor script digest: no test or
  validator reads it, so it was not changed.
- The Atlassian token hint keeps the prompt form but points to a stdin writer for the token, because a
  real token exceeds the 128-byte prompt limit.

## Implementation order

1. Baseline test run. 2. Doctor monitor reasons, tests, doc. 3. Perplexity reason, test, doc.
4. Hook catalog and selection, tests. 5. Skill, impact-map reference, review command.
6. Store-instruction docs, shim hint, jira hint and test. 7. Bumps, changelogs, generated docs.
8. Full acceptance run.

## Fix round 2026-12-15 (code review findings)

Source: an independent code review of this branch (three medium findings, one low). Each was checked
against the code at 6c22588 before it was adopted. Files this round changes:
`rhize-context-manager/hooks/credential-workflow.js`, `tests/skill-map/test_credential_workflow.js`,
`rhize-context-manager/docs/workflow-selection.md`,
`rhize-context-manager/scripts/context_doctor_monitor.py`,
`tests/rhize-context-manager/test_context_doctor.py`, `rhize-context-manager/docs/context-doctor.md`,
`rhize-context-manager/CHANGELOG.md` (the wording of this branch's own unreleased entry only; no
version line changes), this plan. No new version bump: the six bumps on this branch already cover
the change (`python3 scripts/bump_version.py --check --since origin/main` must stay green).

H1. Delete wording. "Delete the stored token" passes the gate through `stored token`, misses the
delete pattern and is classed as a lookup. The delete pattern also accepts a delete or remove verb
followed within 60 characters on the same line by `stored credential(s)`, `stored password(s)` or
`stored token(s)`. The gate itself is unchanged: bare "remove the credentials option" wording with
no Keychain, stored-credential or `security` mention still returns null.

H2. Rename object. "Look up the Keychain item before I rename the config file" is classed as a
rename because the verb matches anywhere. A rename needs its object: the verb (`rename`, `renaming`,
`renamed`, `repoint`, `repointing`, `repointed`) followed within 60 characters on the same line by a
credential noun (`keychain`, `credential`, `secret`, `token`, `password`, `item`, `service`,
`loader`, `reader`, each with an optional `s`), or the passive form (a credential noun, then `was`,
`were`, `is`, `got`, `has been`, `have been`, `being` or `to be`, then `renamed` or `repointed`).
A rename verb whose object is something else leaves the other classes to decide (that example is a
lookup).

H3. Reason code. `security` exit 36 is `errSecInteractionNotAllowed`: a prompt could not be shown,
which also happens with an unlocked Keychain in a non-interactive session. Rename the reason
`monitor_credential_locked` to `monitor_credential_interaction_not_allowed` in the monitor, its
test, the doctor doc and this branch's changelog entry; the doc sentence says what the code means
(the Keychain could not ask for access in this session; unlock it or allow the tool once from an
interactive session). The pinned files `context_doctor_monitor.py` and `test_context_doctor.py`
change, so claude-routines' release pin gets new digests in the same deploy (coordinator).

Tests (`tests/skill-map/test_credential_workflow.js`): "Delete the stored token" and "remove the
stored passwords for the old CRM" give `delete`; "Look up the Keychain item before I rename the
config file" gives `lookup`; "rename the Keychain item", "repoint the readers of the old Keychain
service", "the Keychain token was renamed last month" give `rename`; the two bare-wording null cases
stay null. `tests/rhize-context-manager/test_context_doctor.py` asserts the new reason for exit 36.

Acceptance for this round: `node tests/skill-map/test_credential_workflow.js` and the other
`tests/skill-map/*.js` files pass; `python3 -m pytest tests/rhize-context-manager -q` passes with
the one known deselect (`test_workflow_selection.py::test_procedural_preview_is_optin_and_baseline_unchanged`,
which needs a commit this clone lacks); `python3 scripts/validate_plugin_configs.py`,
`python3 scripts/validate_skill_map.py --check-stale`, `python3 scripts/render_skill_map_docs.py`
and `python3 scripts/bump_version.py --check --since origin/main` report no issue. Nothing private,
no client name and no local path is added: this repository is public.

## Fix round 2 (2026-12-15, second code review)

Source: the second independent review of this branch (three medium findings in the hook) and a design
answer from the same reviewer. Files this round changes:
`rhize-context-manager/hooks/credential-workflow.js`, `tests/skill-map/test_credential_workflow.js`,
`rhize-context-manager/docs/workflow-selection.md`, `rhize-context-manager/CHANGELOG.md` (this branch's
own unreleased entry only; no version line changes), this plan. No new version bump
(`python3 scripts/bump_version.py --check --since origin/main` must stay green). The files pinned by the
context doctor release (`context_doctor*.py`, its config, probes and test) are not touched.

The proximity patterns kept failing because nearness stood in for the verb's object. They are replaced
by clause-scoped matching:

K1. Clauses. After the existing gate and normalisation, split the text into clauses at sentence
punctuation (`.`, `!`, `?`), commas, semicolons, colons, newlines and the word "then" (also "and then",
"before", "after"). Rename and delete are decided per clause; the first clause that selects one wins.

K2. Rename. A clause selects rename only when it has the imperative or gerund verb (`rename`,
`renaming`, `repoint`, `repointing`) followed in the same clause by a credential noun as its object
(`keychain item`, `keychain entry`, `credential`, `secret`, `token`, `password`, `loader`, `reader`,
`service name`, optional plural, with at most a few determiner or adjective words between). The passive
form (credential noun, then was/were/is/got/has been/have been/being/to be, then `renamed` or
`repointed`) still selects rename. "renamed" or "repointed" used as an adjective ("look up the renamed
Keychain item") never does.

K3. Delete. A clause selects delete only when it contains `delete-generic-password` or
`delete-internet-password`, or the verb (`delete`, `deleting`, `remove`, `removing`) followed in the same
clause by `keychain item(s)`, `keychain entry`, `credential(s)`, `stored password(s)` or `stored token(s)`.

K4. Affirmative only. A clause whose verb is negated ("do not", "don't", "never", "without", "no need to",
"must not", "should not", "shouldn't" directly before the verb, allowing an adverb between) selects
neither rename nor delete.

K5. Everything else falls through to the existing store/lookup/unknown decision, unchanged.

K6 (coordinator review). An item named in the standard form (`claude-code:NAME`) is a credential object
for both rename and delete, so "rename claude-code:OLD to claude-code:NEW in the Keychain" selects rename.
A full stop or a colon ends a clause only before white space or at the end of the text, so the colon in
such a name and the dot in `config.json` do not split a clause. Tests: the rename and delete prompts with
a `claude-code:` name; "Rename config.json: then look up the Keychain item" is lookup; "never delete
claude-code:OLD_TOKEN, just look up the Keychain item" is lookup.

Tests (each must fail on the old patterns where the old behaviour was wrong): "Rename the config file,
then look up the Keychain item" is lookup; "look up the renamed Keychain item" is lookup; "Remove the
debug log, then look up the stored token" is lookup; "Do not delete the credential, just look up the
Keychain item" is lookup; "Look up the Keychain item before I rename the config file" stays lookup;
"Delete the stored token" stays delete; "Rename the Keychain item" and "the Keychain item was renamed"
stay rename; a `security delete-generic-password` command stays delete; every existing test stays green.

## Fix round 3 (2026-12-15, third code review, all medium)

Files: rhize-context-manager/hooks/credential-workflow.js, tests/skill-map/test_credential_workflow.js,
rhize-context-manager/docs/workflow-selection.md, rhize-context-manager/CHANGELOG.md (wording of the
unreleased 0.54.0 entry only; no version change).

- K7. Negation is clause-level: a clause that holds a negator (do not, don't, never, without, no need to,
  must not, should not, shouldn't, cannot, can't, won't) before the verb or the command selects neither
  rename nor delete. "Don't rename or delete the Keychain item, just look up the stored token" is a lookup;
  "Look up the stored token. Do not run security delete-generic-password" is a lookup.
- K8. "item(s) in the Keychain" and "item(s) from the Keychain" are credential objects for rename and
  delete: "Rename the item in the Keychain" is a rename.
- K9. A `claude-code:NAME` text is a credential signal for the entry filter, so "Delete
  claude-code:OLD_TOKEN" selects delete without another Keychain word. The item name alone is a signal only for
  a rename or a delete of it; any other text that merely names an item (a lint command, a note) stays
  outside the hook (coordinator review).
- K10. The words between the verb and its object may not include a preposition or relative word
  (containing, with, holding, for, of, in, from, that, which, about): "Rename the file containing
  credentials, then look up the Keychain item" is a lookup. The check covers only the words before the
  object starts, so "delete the item in the Keychain" still selects delete.

Tests: each prompt above, plus every existing case stays green; each new case fails on the old code.
Agreed with Codex in design job 95d2edc5. Accepted limit L9: the hook is advisory wording matching; a miss falls back to the clarification procedure,
and the real gate is `kc-put --delete-old`.

## Main brought in (2026-12-15, main 65029bc)

Main gained rhize-devflow 2.37.1 and rhize-context-manager 0.54.0 while this branch was open, so the branch
no longer applied cleanly. Main is brought into the branch (no rebase, no force push). Conflicts and their
resolution, in .claude-plugin/marketplace.json, CHANGELOG.md, README.md, docs/README.md,
rhize-context-manager/CHANGELOG.md, rhize-context-manager/.claude-plugin/plugin.json,
rhize-context-manager/.codex-plugin/plugin.json, rhize-devflow/.claude-plugin/plugin.json,
rhize-devflow/.codex-plugin/plugin.json, rhize-devflow/CHANGELOG.md and the generated skill map and docs:
- rhize-devflow stays 2.38.0 here, now recorded as 2.37.1 to 2.38.0; main's 2.37.1 entry sits below it.
- rhize-context-manager: main already released 0.54.0 with other content, so this branch's entries move to
  a new minor version made with `scripts/bump_version.py --plugin rhize-context-manager --level minor`
  (0.54.0 to 0.55.0); main's 0.54.0 entry is kept as it is.
- The marketplace version continues from this branch's number.
Files that main changed and this branch did not (refactor_gate.py, the Codex study files, STATE.md) come in
unchanged. The five Context Doctor files pinned by claude-routines are untouched by main.
Checks after: the 14 node tests, the relevant pytest folders, validate_plugin_configs.py,
validate_skill_map.py --check-stale, setup_artifacts.py --check, render_skill_map_docs.py,
bump_version.py --check --since origin/main.

## Fix round 4 (2026-12-16, fourth code review: 3 medium, 1 low, all in the hook)

- A negated rename or delete ("be careful not to delete", "avoid deleting") selected the procedure. The
  negator list gains "not to" and "avoid".
- Two verbs joined by "and" or "or" ("rename files and delete Keychain items") lost the second verb's object.
  The gap between verb and noun now crosses "and" and "or".
- A credential noun used as a modifier of something else ("the token file", "the credentials block") selected
  the procedure. A noun followed by block, section, file, field, line, folder, directory, comment, column,
  table, doc, page, test, fixture, example, option, parser or variable is not the object.
- Low: a bare `claude-code:NAME` anywhere in the prompt satisfied the item check. The item must be named in
  the clause that selects the operation (`changeOperation` returns the clause).
- Tests: seven new cases in `tests/skill-map/test_credential_workflow.js`; five mutation checks killed.
  `rhize-context-manager/docs/workflow-selection.md` and the changelog state the rules.
- Unaffected: the doctor reason codes and the five files pinned by claude-routines
  `scheduled/context-doctor-release.json` (sha256 unchanged).

## Main brought in again (2026-12-16, main c0fa52f)

Main released rhize-ops 0.45.2 and 0.46.0 and rhize-context-manager 0.55.0. Main's versions and changelog
entries are kept; this branch's six bumps were re-made with `scripts/bump_version.py` on top: rhize-devflow
2.38.0, perplexity-research 0.2.3, obsidian-second-brain 1.10.2, seo-aeo-geo 1.7.2, rhize-ops 0.46.1,
rhize-context-manager 0.56.0, marketplace 2.146.0. Managed docs re-rendered with
`scripts/render_skill_map_docs.py`.

Files that arrive from main with this merge and are not changed by this branch (main's content, taken as is):
`rhize-context-manager/docs/skill-advisor.md`, `rhize-context-manager/scripts/build_local_skill_map.py`,
`rhize-context-manager/scripts/skill_advisor.js`, `rhize-ops/docs/agent-bridge.md`,
`rhize-ops/scripts/install_bridge.py`, `scripts/query_skill_map.py`, `scripts/viewer/viewer-template.html`,
`tests/rhize-context-manager/test_build_local_skill_map_inferred.py`, `tests/rhize-ops/test_install_bridge.py`,
`tests/skill-map/test_advisor_edges.py`, `tests/skill-map/test_skill_advisor.js`.

## Main brought in a third time (2026-12-18, main bd11505)

Main released rhize-context-manager 0.56.0 (offline Headroom and quota guard checks in the context doctor),
rhize-ops 0.47.0 and a later fix (ICM workflow skill, process cleanup in the bridge) and a rhize-core bump. Two of
those numbers collide with this branch (rhize-context-manager 0.56.0, rhize-ops 0.46.1). Main's versions and
changelog entries are kept; this branch's bumps of the two plugins are re-made with `scripts/bump_version.py` on
top of main's, and the marketplace version follows. The branch's other four bumps (rhize-devflow,
perplexity-research, obsidian-second-brain, seo-aeo-geo) keep their numbers. Managed docs are re-rendered with
`scripts/render_skill_map_docs.py`.

Files changed on both sides and merged by content: `rhize-context-manager/docs/context-doctor.md`,
`rhize-context-manager/scripts/context_doctor.py`, `tests/rhize-context-manager/test_context_doctor.py`,
`rhize-ops/README.md`, `rhize-context-manager/README.md`, `rhize-context-manager/GUIDE.md`, the changelogs, the
plugin manifests, `README.md`, `docs/README.md`, `generated/skill-map.static.json`. Invariant: after the merge
the context doctor keeps both main's new checks and this branch's Keychain reason codes, and
`tests/rhize-context-manager/test_context_doctor.py` passes with both sets of tests. Three of the five files
pinned by claude-routines `scheduled/context-doctor-release.json` change with this merge, so that pin is
recomputed in the claude-routines pull request from the merged files.

Files that arrive from main with this merge and are not changed by this branch (main's content, taken as is):
`STATE.md`, `evals/parallel-agent-skills/ops-skill-evals.json`, `generated/SKILL-CATALOG.md`,
`generated/skill-map.indexes.json`, `rhize-context-manager/commands/context-doctor.md`,
`rhize-context-manager/scripts/context-doctor.config.json`, `rhize-context-manager/scripts/context_doctor_probes.py`,
`rhize-core/.claude-plugin/plugin.json`, `rhize-core/.codex-plugin/plugin.json`, `rhize-core/CHANGELOG.md`,
`rhize-core/GUIDE.md`, `rhize-core/README.md`, `rhize-core/scripts/evaluation_setup.py`,
`rhize-core/setup/evaluation-catalog.json`, `rhize-ops/GUIDE.md`, `rhize-ops/docs/agent-bridge.md`,
`rhize-ops/scripts/agent_bridge.py`, `rhize-ops/scripts/evaluation_setup.py`,
`rhize-ops/setup/evaluation-catalog.json`, `rhize-ops/skills/SOURCES.md`,
`rhize-ops/skills/cross-model-handoff/SKILL.md`, `rhize-ops/skills/delegate-to-teammate/SKILL.md`,
`rhize-ops/skills/delegate-to-teammate/references/handoff-brief-template.md`,
`rhize-ops/skills/icm-workflow/SKILL.md`, `rhize-ops/skills/icm-workflow/agents/openai.yaml`,
`rhize-ops/skills/icm-workflow/references/patterns.md`, `tests/rhize-core/test_evaluation_setup.py`,
`tests/rhize-ops/test_agent_bridge.py`, `tests/rhize-ops/test_eval_coverage.py`.

## Second merge of main (e64612b, 2026-12-19)

Main moved again while this branch was in review: the context doctor gained a signed n8n heartbeat sink
(rhize-context-manager 0.57.0, marketplace 2.147.0). That number collides with this branch's
rhize-context-manager 0.57.0. Main's versions, manifests and changelog entries are kept; this branch's six bumps
(rhize-devflow, perplexity-research, obsidian-second-brain, seo-aeo-geo, rhize-ops, rhize-context-manager) are
re-made with `scripts/bump_version.py` on top of main's, and the marketplace version follows. Managed docs are
re-rendered with `scripts/render_skill_map_docs.py` and `scripts/build_skill_map.py`.

Files that arrive from main with this merge, each named in full: `.claude-plugin/marketplace.json`,
`.claude/plans/context-doctor-heartbeat-sink-impact-map.md`, `CHANGELOG.md`, `README.md`, `docs/README.md`,
`rhize-context-manager/.claude-plugin/plugin.json`, `rhize-context-manager/.codex-plugin/plugin.json`,
`rhize-context-manager/CHANGELOG.md`, `rhize-context-manager/GUIDE.md`, `rhize-context-manager/README.md`,
`rhize-context-manager/docs/context-doctor.md`, `rhize-context-manager/scripts/context_doctor.py`,
`rhize-context-manager/scripts/context_doctor_monitor.py`, `tests/rhize-context-manager/test_context_doctor.py`.

Changed on both sides and merged by content:

- `rhize-context-manager/scripts/context_doctor_monitor.py`: main's structure (sinks, heartbeat, `_keychain`
  unchanged for the heartbeat secret) is kept. This branch's reason codes are added beside it: the table
  `CREDENTIAL_REASONS`, a helper `_keychain_status` that returns the exit status with the output, the Sentry sink
  returning the reason for the exit and the configured `service` (a timeout of the lookup gives
  `monitor_credential_timeout`), and `check_in` copying `service` to the top-level failed result.
- `rhize-context-manager/scripts/context_doctor.py`: `monitor_lines` prints `(<reason> <service>)` on the phase
  line and on the Sentry sink line; a heartbeat line has no service.
- `tests/rhize-context-manager/test_context_doctor.py`: both sets of tests are kept; one test added
  (`test_monitor_lines_name_service_on_sentry_lines_only`).
- `rhize-context-manager/docs/context-doctor.md`: main's heartbeat sections with this branch's reason rows, the
  `service` field and the console line.
- The changelogs keep both sides' entries; this branch's version-bump lines are removed and re-made by the tool.

Invariants: the heartbeat sink behaves exactly as on main (its tests are unchanged and pass); a Sentry Keychain
failure still carries a reason per exit status and the service name, never a value; the five files pinned by
claude-routines `scheduled/context-doctor-release.json` change with this merge, so that pin is re-made in the
claude-routines pull request to this branch's pushed commit, and again to main's commit after this pull request
merges.

Acceptance: `python3 -m pytest tests/rhize-context-manager/test_context_doctor.py -q` passes with both sets;
`python3 -m pytest tests/rhize-context-manager -q` has only the known shallow-clone failure;
`python3 scripts/bump_version.py --check --since origin/main` passes on the committed head.

## Third merge of main (a07d6d5, 2026-12-22)

Main moved again before the merge: two fixes of the skill study in rhize-context-manager (follow-ups after large
tool output; metadata and in-turn follow-ups left out of task selection), each with a patch bump of
rhize-context-manager and of the marketplace. They collide with this branch's bump lines only. Main's versions,
manifests and changelog entries are kept; this branch's six bumps (rhize-devflow, perplexity-research,
obsidian-second-brain, seo-aeo-geo, rhize-ops, rhize-context-manager) are re-made with `scripts/bump_version.py`
on top of main's, and the marketplace version follows. Managed docs are re-rendered with
`scripts/render_skill_map_docs.py` and `scripts/build_skill_map.py`.

Files that arrive from main with this merge, each named in full: `.claude-plugin/marketplace.json`,
`CHANGELOG.md`, `README.md`, `STATE.md`, `docs/README.md`, `docs/typed-decisions/claude-skill-advice-study.md`,
`rhize-context-manager/.claude-plugin/plugin.json`, `rhize-context-manager/.codex-plugin/plugin.json`,
`rhize-context-manager/CHANGELOG.md`, `rhize-context-manager/GUIDE.md`, `rhize-context-manager/README.md`,
`rhize-context-manager/hooks/lib/codex-study.js`, `rhize-context-manager/hooks/lib/skill-study.js`,
`rhize-context-manager/hooks/skill-router.js`, `tests/rhize-context-manager/test_codex_study.py`,
`tests/rhize-context-manager/test_skill_study.py`.

Changed on both sides: only the version lines, the changelogs and the rendered version tables. No source file of
this branch (the context doctor, its monitor, the Keychain hook, their tests and docs) is touched by main's two
commits, and this branch touches none of the three hook files that main changed.

Invariants: main's skill study behaves exactly as on main (its tests arrive unchanged and pass); the five files
pinned by claude-routines `scheduled/context-doctor-release.json` have the same content as at f52fe09 (the pin's
digests stay equal; only its commit is re-made to main's commit after this pull request merges).

Acceptance: `python3 -m pytest tests/rhize-context-manager -q` and `python3 -m pytest tests/config-lint -q` pass
(apart from failures that main has in this container too); `python3 scripts/bump_version.py --check --since
origin/main` passes on the committed head.
