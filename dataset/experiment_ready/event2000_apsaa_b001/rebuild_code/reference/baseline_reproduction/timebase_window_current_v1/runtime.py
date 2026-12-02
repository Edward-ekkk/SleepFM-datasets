"""Source, population and artifact guards shared by the window experiment."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import random
import tempfile
from datetime import datetime

import numpy as np

OOF_INTERFACE_VERSION = 'strict_oof_v1'


def now():
    return datetime.now().astimezone().isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024**2), b''):
            h.update(block)
    return h.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name+'.', suffix='.pending', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_torch(path, value):
    import torch
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+'.pending')
    torch.save(value, temporary)
    os.replace(temporary, path)


def validate_sources(root):
    root = Path(root).resolve()
    release = read(root/'SOURCE_RELEASE.json')
    files = release.get('files')
    if not isinstance(files, dict) or not files:
        raise ValueError('NONEMPTY_SOURCE_RELEASE_REQUIRED')
    code = (root/'code').resolve()
    for rel, expected in files.items():
        path = (code/rel).resolve()
        if not path.is_relative_to(code) or not path.is_file() or sha(path) != expected:
            raise ValueError('SOURCE_IDENTITY_CHANGED:'+str(rel))
    for name, key in [('CONFIG.json','config_sha256'), ('METHOD_CONTRACT.json','method_contract_sha256')]:
        if sha(root/name) != release.get(key):
            raise ValueError('FROZEN_CONTRACT_CHANGED:'+name)
    for name, expected in release.get('external_sources', {}).items():
        if not Path(name).is_file() or sha(name) != expected:
            raise ValueError('EXTERNAL_SOURCE_CHANGED:'+name)
    return release


def check_data(root):
    root = Path(root)
    admission = read(root/'data/DATA_ADMISSION.json')
    if admission.get('status') != 'PASSED':
        raise ValueError('FULL_DATA_ADMISSION_REQUIRED')
    expected = admission.get('manifest_sha256')
    if not expected or sha(root/'data/MANIFEST.json') != expected:
        raise ValueError('DATA_MANIFEST_CHANGED')
    for name, key in [('SOURCE_BINDING.json','source_binding_sha256'), ('LABEL_INPUT_AUDIT.json','audit_sha256')]:
        if sha(root/'data'/name) != admission.get(key):
            raise ValueError('DATA_ADMISSION_BINDING_CHANGED:'+name)
    for flag in ('CURRENT_roles_preserved','protected_outcomes_unread','input_geometry_preserved',
                 'original_resp_labels_exact','TRAIN_waveforms_exact','input_window_plan_unchanged',
                 'sleep_exact_prior_release'):
        if admission.get(flag) is not True:
            raise ValueError('DATA_ADMISSION_FLAG_REQUIRED:'+flag)
    manifest = read(root/'data/MANIFEST.json')
    return manifest, admission


def check_run(run):
    run = Path(run).resolve()
    config = read(run/'CONFIG.json')
    root = Path(config['root_run']).resolve()
    if run.parent != root/'models' or config['task'] not in ('respiratory','sleep'):
        raise ValueError('ISOLATED_MODEL_NAMESPACE_REQUIRED')
    validate_sources(root)
    if not Path(__file__).resolve().is_relative_to((root/'code').resolve()):
        raise ValueError('IMPORTED_RUNTIME_OUTSIDE_FROZEN_CODE')
    if sha(root/'SOURCE_RELEASE.json') != config['root_source_release_sha256']:
        raise ValueError('ROOT_RELEASE_CHANGED')
    release = read(run/'SOURCE_RELEASE.json')
    registry = read(root/'MODELS_RELEASE.json')
    expected = registry['models'][config['task']]
    if (Path(expected['run']).resolve()!=run or expected['source_release_sha256']!=sha(run/'SOURCE_RELEASE.json')
            or registry.get('source_release_sha256')!=sha(root/'SOURCE_RELEASE.json')
            or release.get('root_source_release_sha256')!=sha(root/'SOURCE_RELEASE.json')
            or release.get('config_sha256')!=sha(run/'CONFIG.json')
            or release.get('method_contract_sha256')!=sha(run/'METHOD_CONTRACT.json')):
        raise ValueError('MODEL_SOURCE_BINDING_CHANGED')
    manifest, admission = check_data(root)
    root_config = read(root/'CONFIG.json')
    if root_config.get('evaluation_scope')=='strict_oof':
        allow=root_config.get('fit_people',{})
        if set(allow)!={'train','val_cal','val_select'} or not root_config.get('evaluation_people'):
            raise ValueError('STRICT_OOF_ALLOWLISTS_REQUIRED')
        if set(root_config['evaluation_people']) & set().union(*(set(x) for x in allow.values())):
            raise ValueError('STRICT_OOF_TARGET_USED_IN_FITTING')
    identity = dict(root_source_release_sha256=sha(root/'SOURCE_RELEASE.json'),
                    model_config_sha256=sha(run/'CONFIG.json'),
                    data_manifest_sha256=sha(root/'data/MANIFEST.json'), task=config['task'])
    return root, root_config, config, manifest, admission, identity


def fitting_rows(rows, role, fit_people=None):
    if role not in ('train','val_cal','val_select'):
        raise ValueError('DEVELOPMENT_ROLE_REQUIRED')
    groups = {}
    answer = []
    reserved = {r.get('canonical_person_id') for r in rows if r.get('reserved_patient')}
    for row in rows:
        if row.get('status') != 'READY' or row.get('usage_role') not in ('train','val_cal','val_select'):
            continue
        person = row.get('canonical_person_id')
        if not person or person in reserved or row.get('reserved_patient') or row.get('fitting_prohibited'):
            raise ValueError('PROTECTED_PERSON_IN_FITTING')
        old = groups.setdefault(person, row['usage_role'])
        if old != row['usage_role']:
            raise ValueError('CROSS_VISIT_ROLE_OVERLAP')
        if row['usage_role'] == role and (fit_people is None or person in set(fit_people[role])):
            answer.append(row)
    if fit_people is not None:
        if set(fit_people)!= {'train','val_cal','val_select'}:
            raise ValueError('ALL_OOF_ROLE_ALLOWLISTS_REQUIRED')
        if {r['canonical_person_id'] for r in answer} != set(fit_people[role]):
            raise ValueError('OOF_ROLE_ALLOWLIST_NOT_EXACT:'+role)
    if not answer:
        raise ValueError('EMPTY_DEVELOPMENT_ROLE:'+role)
    return answer


def set_seed(seed=42, threads=4):
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(threads)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True


def rng_state():
    import torch
    return dict(python=random.getstate(), numpy=np.random.get_state(), torch=torch.get_rng_state(),
                cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [])


def restore_rng(state):
    import torch
    random.setstate(state['python'])
    np.random.set_state(state['numpy'])
    torch.set_rng_state(state['torch'])
    if state['cuda']:
        torch.cuda.set_rng_state_all(state['cuda'])
