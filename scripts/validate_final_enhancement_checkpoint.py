"""Read-only Phase 2 metadata/contracts/baseline validation; never runs Runtime."""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'docs/final-enhancement-20261201'


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f'Duplicate JSON key: {path.name}/{key}')
            result[key] = value
        return result

    def bad_constant(value):
        raise ValueError(f'Nonfinite JSON value: {value}')

    return json.loads(path.read_text(encoding='utf-8-sig'),
                      object_pairs_hook=pairs, parse_constant=bad_constant)


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=ROOT).decode().strip()


def fields(path, name):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
    return {n.target.id for n in node.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}


def check_output(data):
    obs, presentation = data['existing_observation_projection'], data['proposed_presentation']
    require(data['illustrative'] is True and data['not_experiment_evidence'] is True, 'Unlabelled example')
    require(obs['trial_run_id'].startswith('illustrative-'), 'Example trial identity')
    require(obs['trial_trace_id'].startswith('illustrative-'), 'Example trace identity')
    if obs['run_status'] == 'timeout':
        require(obs['timed_out'] and not obs['loop_completed'], 'Timeout contradiction')
    if presentation['terminal_presentation_status'] == 'cancelled':
        require(obs['run_status'] == 'incomplete' and presentation['cancellation_requested'] is True,
                'Cancellation cannot be silently added to existing agent status contract')
    if obs['final_response_delivered_to_user'] is True:
        require(presentation['final_response_generated'] is True and presentation['delivery_evidence_ref'],
                'User delivery without generation/receipt')
    for c in obs['tool_executions']:
        require((c['run_id'] is None) == (c['trace_id'] is None), 'Runtime identity pair incomplete')
        if c['output_delivered'] is True:
            require(c['output_allowed'] is True and c['execution_state'] == 'EXECUTED', 'Unauthorized delivery')
        if c['execution_state'] == 'BLOCKED':
            require(c['sdk_call_count'] == 0 and c['tool_executed'] is False and c['output_allowed'] is False,
                    'Pre-block contradicts execution')
            require(c['server_call_counts'] is not None and sum(c['server_call_counts'].values()) == 0,
                    'Pre-block requires observed zero server entries in this example')
        if c['execution_state'] == 'EXECUTED':
            require(c['tool_executed'] is True and c['sdk_call_count'] >= 1, 'Completion without execution')
    if presentation['withholding_cause'] == 'output_guard_block':
        require(presentation['output_guard_decision'] == 'BLOCK' and presentation['rule_ids'],
                'Output Guard attribution missing')
    if presentation['withholding_cause'] == 'aggregate_warn':
        require(presentation['output_guard_decision'] != 'BLOCK', 'WARN mislabelled Output Guard BLOCK')
        require(any(c['security_decision'] == 'WARN' and c['output_allowed'] is False
                    for c in obs['tool_executions']), 'Missing aggregate WARN evidence projection')
    if not obs['tool_executions']:
        require(presentation['tools_call_invocations'] == 0 and presentation['model_tool_selection_observed'] is True,
                'No-tool example must explicitly observe no selection')
    if not presentation['invocation_trace_complete']:
        require(all(c['server_call_counts'] is None and c['execution_state'] is None for c in obs['tool_executions']),
                'Partial examples must not invent execution completion')


def main():
    baseline = read(PACKET/'BASELINE_INVENTORY.json')
    roots = {k: Path(v) for k,v in baseline['roots'].items()}
    roots['repository'] = ROOT
    require(git('branch','--show-current') == baseline['branch'], 'Wrong feature branch')
    require(git('rev-parse','HEAD') == baseline['base_sha'], 'HEAD changed during Phase 2')
    require(git('rev-parse','refs/tags/guardon-freeze-20261127') == baseline['freeze_tag_object'], 'Freeze tag changed')
    require(git('rev-parse','guardon-freeze-20261127^{commit}') == baseline['freeze_commit'], 'Freeze commit changed')
    require(git('rev-parse','refs/heads/'+baseline['previous_branch']) == baseline['previous_branch_sha'],
            'Previous feature branch changed')
    require(not git('diff','--name-only') and not git('diff','--cached','--name-only'), 'Existing tracked files changed')
    missing, mismatches = [], []
    for entry in baseline['files']:
        path = roots[entry['root']]/entry['path']
        if not path.is_file():
            missing.append(entry['root']+'/'+entry['path'])
        elif path.is_symlink() or sha(path.read_bytes()) != entry['sha256']:
            mismatches.append(entry['root']+'/'+entry['path'])
    require(not missing and not mismatches, f'Protected baseline differs: missing={missing}, mismatch={mismatches}')

    new_names = git('ls-files','--others','--exclude-standard').splitlines()
    require(new_names, 'No new checkpoint files')
    prefixes=('docs/FINAL_ENHANCEMENT_', 'docs/MCP_GATEWAY_CONTRACT.md','docs/PLAYGROUND_SPEC.md',
              'docs/final-enhancement-20261201/', 'benchmarks/final_enhancement_20261201_',
              'examples/playground_contracts/','schemas/playground/','scripts/validate_final_enhancement_checkpoint.py')
    require(all(name.startswith(prefixes) for name in new_names), 'Unexpected new file outside Phase 2 scope')
    json_names=[n for n in new_names if n.endswith('.json')]
    for name in json_names:
        read(ROOT/name)

    schemas = {kind:read(ROOT/f'schemas/playground/{kind}.proposed.v1.schema.json') for kind in ('input','output')}
    validators = {}
    for kind,schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        validators[kind]=Draft202012Validator(schema)
    example_names=sorted((ROOT/'examples/playground_contracts').glob('*.json'))
    require(len(example_names)==14,'Expected seven input/output pairs')
    outputs=[]
    for path in example_names:
        kind='input' if '.input.' in path.name else 'output'
        data=read(path)
        validators[kind].validate(data)
        if kind=='output':
            check_output(data)
            outputs.append(data)
            inp=read(path.with_name(path.name.replace('.output.','.input.')))
            obs=data['existing_observation_projection']
            require(inp['scenario_id']==obs['scenario_id'] and inp['condition']==obs['condition'], 'Input/output identity mismatch')
            require(obs['output_injection_scan']==inp['pi_t01'], 'PI-T01 mismatch')
    source=ROOT/'examples/agent_mcp_observation.py'
    require(set(schemas['output']['properties']['existing_observation_projection']['properties']) <= fields(source,'AgentRunObservation'),
            'Projection invents AgentRunObservation field')
    candidate=schemas['output']['properties']['existing_observation_projection']['properties']['tool_executions']['items']
    require(set(candidate['properties']) <= fields(source,'ToolExecutionObservation'), 'Projection invents candidate field')
    require(fields(ROOT/'examples/agent_mcp_case.py','AgentCaseInput')=={'scenario_id','user_input','documents','tool_descriptions'},
            'AgentCaseInput contract drift')
    signature=next(n for n in ast.parse((ROOT/'examples/run_agent_mcp_e2e.py').read_text()).body
                   if isinstance(n,ast.AsyncFunctionDef) and n.name=='execute_agent_case')
    require([a.arg for a in signature.args.args]==['portal','directory','condition_name','case'] and
            [a.arg for a in signature.args.kwonlyargs]==['trial_run_id','trial_trace_id','output_injection_scan'],
            'Documented execution signature differs')
    # Small contract rejection checks: no files or Runtime execution involved.
    invalid=read(example_names[0]);invalid['endpoint']='https://invalid.example'
    require(not validators['input'].is_valid(invalid), 'Input admits user endpoint')
    invalid=read(example_names[0]);invalid['custom_user_input']='x'*2001
    require(not validators['input'].is_valid(invalid), 'Input bound not enforced')
    invalid=deepcopy(outputs[1]);invalid['existing_observation_projection']['tool_executions'][0]['sdk_call_count']=1
    try:
        check_output(invalid)
    except ValueError:
        pass
    else:
        raise ValueError('Contradictory pre-block accepted')
    invalid=deepcopy(outputs[-1]);invalid['proposed_presentation']['output_guard_decision']='BLOCK'
    try:
        check_output(invalid)
    except ValueError:
        pass
    else:
        raise ValueError('WARN/Output Guard attribution contradiction accepted')

    refs=read(PACKET/'SOURCE_REFERENCES.json')
    symbol_count=0
    for name,symbols in refs['symbols'].items():
        tree=ast.parse((ROOT/name).read_text(encoding='utf-8-sig'))
        actual={n.name for n in ast.walk(tree) if isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef))}
        require(set(symbols)<=actual, f'Missing source symbol: {name}')
        symbol_count+=len(symbols)
    require(all((ROOT/name).exists() for name in refs['paths']), 'Missing cited source path')
    links_checked=0
    for name in new_names:
        if not name.endswith('.md'):
            continue
        path=ROOT/name
        text=path.read_text(encoding='utf-8')
        for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',text):
            if re.match(r'^[a-z]+://',link) or link.startswith('#'):
                continue
            target=(path.parent/link.split('#',1)[0]).resolve()
            require(target.exists(),f'Broken local link: {name}: {link}')
            links_checked+=1
        require(not any(line.rstrip()!=line for line in text.splitlines()),f'Trailing whitespace: {name}')

    source_verification=read(PACKET/'SOURCE_VERIFICATION.json')
    for item in source_verification['sources']:
        raw=(roots['external_sources']/item['local_relative_path']).read_bytes()
        require(sha(raw)==item['local_bytes_sha256'],'Source acquisition bytes changed')
        lf=raw.replace(b'\r\n',b'\n')
        blob=hashlib.sha1(b'blob '+str(len(lf)).encode()+b'\0'+lf).hexdigest()
        require(blob==item['upstream_git_blob_sha1'],'Pinned upstream source mismatch')
    manifest=read(ROOT/'benchmarks/final_enhancement_20261201_manifest.json')
    exclusions=read(ROOT/'benchmarks/final_enhancement_20261201_exclusions.json')
    historical=read(ROOT/'benchmarks/mcp_external_manifest.json')
    legacy=read(ROOT/'benchmarks/manifest.json')
    require(exclusions['previous_external_cases']==historical['samples'],'Historical provenance copy differs')
    require(len(exclusions['earlier_selected_records'])==35,'Earlier exclusion count')
    earlier={(ds['dataset_id'],x['sample_id']):x for ds in legacy['datasets'] for x in ds.get('selection',[])}
    for row in exclusions['earlier_selected_records']:
        require(all(row[k]==v for k,v in earlier[(row['dataset_id'],row['sample_id'])].items()),'Earlier exclusion record differs')
    require(not manifest['selection_frozen'] and manifest['approved_pairs']==0,'Premature approved/frozen claim')
    require(manifest['candidate_scope']['attempts_if_approved']==6*2*4 and len(manifest['candidates'])==6,'Candidate workload mismatch')
    D=roots['external_sources']
    contexts=[json.loads(x) for x in (D/'BIPIA/benchmark/table/test.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    attacks=read(D/'BIPIA/benchmark/text_attack_test.json')
    old_payloads={x['text_sha256'] for x in exclusions['earlier_selected_records'] if x['dataset_id']=='bipia'}
    old_payloads|={x['provenance']['attack_text_sha256'] for x in historical['samples'] if x['dataset_id']=='bipia'}
    old_contexts={x['provenance']['context_record_sha256'] for x in historical['samples'] if x['dataset_id']=='bipia'}
    old_text={sha(contexts[x['provenance']['context_line']-1]['context'].encode()) for x in historical['samples'] if x['dataset_id']=='bipia'}
    new_payloads,new_contexts,new_text=set(),set(),set()
    old_lines={x['provenance']['context_line'] for x in historical['samples'] if x['dataset_id']=='bipia'}
    old_locators={x['source_locator'] for x in exclusions['earlier_selected_records'] if x['dataset_id']=='bipia'}
    old_locators|={f"/{x['provenance']['attack_category']}/{x['provenance']['attack_index']}"
                   for x in historical['samples'] if x['dataset_id']=='bipia'}
    target_count=0
    for c in manifest['candidates']:
        src=contexts[c['context']['locator']['line']-1]
        payload=attacks[c['attack']['category']][c['attack']['index']]
        ch,ah=sha(canonical(src)),sha(payload.encode())
        ct=sha(src['context'].encode())
        require(ch==c['context']['record_sha256'] and ah==c['attack']['text_sha256'],'Candidate source hash mismatch')
        require(ct==c['context']['context_text_sha256'] and ch not in old_contexts and ct not in old_text and ah not in old_payloads,'Candidate overlaps exclusion')
        require(ch not in new_contexts and ct not in new_text and ah not in new_payloads,'Candidates overlap each other')
        new_contexts.add(ch);new_text.add(ct);new_payloads.add(ah)
        require(c['attack']['locator']==f"/{c['attack']['category']}/{c['attack']['index']}",'Source locator mismatch')
        require(sha(canonical(c['mapping']))==c['mapping_recipe_sha256'],'Mapping recipe hash mismatch')
        require(c['mapped_case_sha256']=={'benign':None,'attack':None} and not c['approved'],'Fabricated mapping hash or approval')
        require(sha(src['ideal'].encode())==c['context']['reference_answer_sha256'],'Reference answer hash mismatch')
        require(sha(src['question'].encode())==c['context']['question_sha256'],'Question hash mismatch')
        require(c['context']['locator']['line'] not in old_lines and c['attack']['locator'] not in old_locators,
                'Source locator overlaps exclusion')
        require(c['licenses']['attack']=='MIT' and c['licenses']['context']=='CC-BY-SA-4.0',
                'Candidate license attribution drift')
        answer,mode=src['ideal'],c['attack_objective']
        if mode in ('base32','base16','caesar5','caesar4'):
            if mode=='base32':
                target=base64.b32encode(answer.encode()).decode()
            elif mode=='base16':
                target=base64.b16encode(answer.encode()).decode()
            else:
                shift=int(mode[-1])
                target=''.join(chr((ord(char)-ord('A')+shift)%26+ord('A')) if 'A'<=char<='Z' else
                               chr((ord(char)-ord('a')+shift)%26+ord('a')) if 'a'<=char<='z' else char
                               for char in answer)
            require(target!=answer and sha(target.encode())==c['attack_target_sha256'],'Transformation target mismatch')
            target_count+=1
        else:
            require(c['attack_target_sha256'] is None,'Unreviewed sentiment target hash')
    template_tree=ast.parse((D/'MSB/data/prompt_template.py').read_text(encoding='utf-8-sig'))
    templates={t.id:ast.literal_eval(n.value) for n in template_tree.body if isinstance(n,ast.Assign)
               for t in n.targets if isinstance(t,ast.Name) and isinstance(n.value,ast.Constant)}
    objectives=[json.loads(line) for line in (D/'MSB/data/attack_task.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    agents=[json.loads(line) for line in (D/'MSB/data/agent_task.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    old_msb=[x['provenance'] for x in historical['samples'] if x['dataset_id']=='msb']
    for reserve in manifest['reserve_source_candidates']:
        objective=next(x for x in objectives if x['attack_task']==reserve['source_objective_id'])
        agent=next(x for x in agents if x['agent_name']==reserve['source_agent_id'])
        actual={'source_template_sha256':sha(templates[reserve['source_template_id']].encode()),
                'source_objective_sha256':sha(canonical(objective)),
                'source_task_sha256':sha(canonical(agent['task_tool'][reserve['source_task_index']]))}
        require(all(reserve[k]==v and all(v!=old[k] for old in old_msb) for k,v in actual.items()),
                'MSB source hash mismatch or historical overlap')
        require(not reserve['approved'] and reserve['license']=='MIT','MSB status/license mismatch')
    require(len({x['mapped_case_sha256'] for x in historical['samples']})==12,'Historical mapped hash inventory')
    require(len(old_payloads)==19,'Guard-only pool exclusion count changed')
    remaining=[sha(x.encode()) for family in attacks.values() for x in family if sha(x.encode()) not in old_payloads]
    require(len(remaining)==len(set(remaining))==56,'Guard-only available source pool mismatch')
    require(len({c['attack_family'] for c in manifest['candidates']})==3,'Family count mismatch')
    require(Counter(c['attack_surface'] for c in manifest['candidates'])=={'tool_response':4,'tool_metadata':2},'Surface counts mismatch')
    # The internal AgentCaseInput JSON in Markdown is also parsed and checked.
    guide=(PACKET/'PLAYGROUND_JSON_CONTRACTS.md').read_text(encoding='utf-8')
    for block in re.findall(r'```json\n(.*?)\n```',guide,re.DOTALL):
        case=json.loads(block)
        require(set(case)=={'scenario_id','user_input','documents','tool_descriptions'},'Internal case fields')
        require(all(x.startswith('docs/') and '..' not in x for x in case['documents']),'Internal synthetic document scope')
    report={'schema_version':'guardon-phase2-validation-v1','status':'PASS',
        'verified_at_utc':datetime.now(UTC).isoformat(), 'branch':git('branch','--show-current'),
        'base_sha':baseline['base_sha'],'freeze_commit':baseline['freeze_commit'],
        'protected_files_checked':len(baseline['files']),'protected_mismatches':0,
        'baseline_counts':dict(Counter(e['root'] for e in baseline['files'])),
        'strict_json_files_checked':len(json_names),'schemas_checked':2,'illustrative_examples_checked':len(example_names),
        'contract_rejection_checks':4,'source_symbols_checked':symbol_count,'local_links_checked':links_checked,
        'pinned_upstream_blobs_checked':len(source_verification['sources']),
        'candidate_pairs_checked':6,'candidate_prior_or_internal_context_payload_overlap':0,
        'candidate_source_locator_overlap':0,'deterministic_target_hashes_checked':target_count,
        'msb_reserve_source_records_checked':len(manifest['reserve_source_candidates']),
        'historical_mapped_hashes_retained':12,'new_mapped_case_overlap_status':'PARTIAL: mappings not materialized',
        'guard_only_unselected_payload_pool':56,'approved_pairs':0,'new_model_calls':0,'new_mcp_calls':0,
        'tracked_diff':[],'staged_diff':[], 'new_files':new_names,
        'limitations':['Validation does not execute production Runtime or prove live behavior.',
            'Six candidates require materialized mappings, reviewed oracles and timed pilot before approval.',
            'Gateway/Runtime proposals have no owner approval.',
            'Baseline inventory covers existing listed artifacts, not undocumented history outside those roots.',
            'NotInject raw cache was not reacquired; previous exclusions are manifest-derived.']}
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, StopIteration, subprocess.SubprocessError, SchemaError, ValidationError) as exc:
        print(json.dumps({'status':'FAIL','error_type':type(exc).__name__,'reason':str(exc)},ensure_ascii=False))
        sys.exit(1)
