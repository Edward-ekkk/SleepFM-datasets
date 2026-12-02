"""Source, data and complete-epoch binding for new isolated experiment runs."""
from pathlib import Path
from event_count_smallcnn.runtime import read, write, sha, now, guard, install_signals, check_sources


def check_run(run):
    run = Path(run)
    release = check_sources(run)
    config = read(run / 'CONFIG.json')
    binding = read(run / 'INPUT_BINDING.json')
    for key in ('manifest', 'admission'):
        if sha(binding[key + '_path']) != binding[key + '_sha256']:
            raise ValueError('INPUT_HASH_MISMATCH:' + key)
    admission = read(binding['admission_path'])
    if admission['status'] != 'PASSED':
        raise ValueError('FULL_DATA_ADMISSION_REQUIRED')
    manifest = read(binding['manifest_path'])
    roles = {}
    for row in manifest['rows']:
        person, role = row['person_id'], row['analysis_role']
        if person in roles and roles[person] != role:
            raise ValueError('PERSON_ROLE_OVERLAP')
        roles[person] = role
        if role.startswith('cp_') and row.get('train_eligible'):
            raise ValueError('PATIENT_HOLDOUT_MARKED_TRAIN_ELIGIBLE')
    identity = dict(model_id=config['run_id'], variant=config['variant'],
                    source_release_sha256=release, manifest_sha256=binding['manifest_sha256'],
                    input_binding_sha256=sha(run / 'INPUT_BINDING.json'),
                    contract_sha256=sha(run / 'METHOD_CONTRACT.json'),
                    random_initialization=True, old_checkpoint_loaded=False)
    return config, manifest, identity


def atomic_torch(path, value):
    import torch
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.pending')
    torch.save(value, tmp)
    tmp.replace(path)
