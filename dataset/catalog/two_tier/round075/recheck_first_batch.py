"""Locate first-batch comparisons with PSG-IPA lacking a continuous two-lead anchor."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round070"))
import recover_pairs as screening
import masked_native_correlation as fragmented
sys.path.insert(0,str(HERE.parent/"round060"))
from check_windows import ApsaaArchive


def load_algorithm(path):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != screening.ALGOHASH:
        raise ValueError("Frozen screening algorithm checksum mismatch")
    spec = importlib.util.spec_from_file_location("frozen_dedup", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def query_array(source):
    raw = screening.fetch(source["url"], source["public_sha256"])
    with np.load(BytesIO(raw), allow_pickle=False) as data:
        values, valid = data["x"].astype("<f4"), data["signal_valid_1s"]
    if list(values.shape) != source["expected_shape"]:
        raise ValueError(f"Wrong source shape for {source['key']}")
    # Compare both historical SpO2 scales against the archived four-channel identity.
    for factor in (1, 100):
        x = values.copy()
        x[1] *= factor
        archive = BytesIO()
        np.savez_compressed(archive, x=x, signal_valid_1s=valid)
        if screening.digest(archive.getvalue()) == source["archive_sha256"]:
            for lead, role in enumerate(screening.ROLES):
                if screening.digest(x[lead].tobytes()) != source["channel_sha256"][role]:
                    raise ValueError(f"Channel checksum mismatch for {source['key']} {role}")
            return x
    raise ValueError(f"Could not reproduce the archived fingerprint for {source['key']}")


def native_source(source,archive):
    site=source.get("cohort","OSASUD")
    if site=="OSASUD":
        return query_array(source)
    rid=source["key"]
    if site=="APSAA":
        x=np.empty(source["expected_shape"],dtype="<f4")
        for i,c in enumerate(source["channels"]):
            assert c["role"]==screening.ROLES[i]
            native=np.loadtxt(BytesIO(archive.member(c)),skiprows=1,dtype="<f8",ndmin=1)
            if screening.digest(native.tobytes())!=c["vector_sha256"]:
                raise ValueError(f"Original CSV values differ for {rid} {c['role']}")
            if c["role"]=="SpO2":
                assert c["hz"]==3
                x[i]=native[np.arange(x.shape[1],dtype=np.int64)*3//32]
            else:
                assert c["hz"]==50
                x[i]=resample_poly(native,16,25)[:x.shape[1]]
    elif site=="PHYSIONET_2018":
        x,_=screening.read_query_array({"row":{"record_id":rid}},source)
    else:
        raise ValueError("Unknown source")
    data=BytesIO()
    np.save(data,x,allow_pickle=False)
    if screening.digest(data.getvalue())!=source["archive_sha256"]:
        raise ValueError(f"Reconstructed four-channel array for {rid} differs from archived input")
    for i,role in enumerate(screening.ROLES):
        if screening.digest(x[i].tobytes())!=source["channel_sha256"][role]:
            raise ValueError(f"Channel identity mismatch for {rid} {role}")
    return x


def query_features(source, algorithm, archive):
    x = native_source(source,archive)
    _, features = algorithm.signal_features(x)
    coarse, usable = [], []
    for template in source["templates"]:
        start = template["start_seconds"]
        kind = template["kind"]
        sample = algorithm.coarse(features[kind,start:start + 600])
        sample -= sample.mean()
        coarse.append((sample / np.linalg.norm(sample)).astype(np.float32))
        segment = x[list(screening.LEADS), start*screening.FS:start*screening.FS + screening.WIDTH]
        usable.append(np.isfinite(segment).all(axis=1) & (np.std(segment,axis=1,dtype=np.float64)>1e-12))
    return dict(key=source["key"], templates=source["templates"], support=screening.support(x),
                usable=usable, coarse=coarse)


def reference_input(source):
    public_path = f"{screening.REV}/dataset/experiment_ready/additional_v1/signals/PSG_IPA/{source['key']}.npz"
    if source["url"] != "https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/"+public_path:
        raise ValueError("Reference URL does not match the published source")
    return dict(canonical_key=["PSG_IPA",source["key"]], expected_shape=source["expected_shape"],
                source_sha256=source["archive_sha256"],
                source_descriptor={"source_published_sha256":source["public_sha256"]})


def checked_features(source,algorithm,archive,cache):
    if cache is None:
        return query_features(source,algorithm,archive)
    identity = sha256(json.dumps(source,sort_keys=True).encode()+Path(__file__).read_bytes()+screening.ALGOHASH.encode()).hexdigest()
    dest = cache/(identity+".json")
    if dest.is_file():
        saved = json.loads(dest.read_bytes())
        features = saved["features"]
        if saved["sha256"]!=sha256(json.dumps(features,sort_keys=True).encode()).hexdigest():
            raise ValueError("Damaged local feature checkpoint")
        return features
    features=query_features(source,algorithm,archive)
    features["coarse"]=[x.tolist() for x in features["coarse"]]
    features["usable"]=[x.tolist() for x in features["usable"]]
    doc=dict(features=features,sha256=sha256(json.dumps(features,sort_keys=True).encode()).hexdigest())
    with NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(json.dumps(doc).encode())
    Path(f.name).replace(dest)
    print("Verified public input",source["key"],flush=True)
    return features


def compare(inputs, algorithm, archive=None,cache=None):
    with ThreadPoolExecutor(3) as pool:
        queries = list(pool.map(lambda source: checked_features(source,algorithm,archive,cache), inputs["queries"]))
    references = [reference_input(r) for r in inputs["references"]]
    screens = [screening.describe_ref(r,queries,algorithm) for r in references]
    pairs = [pair for screen in screens for pair in screen["pairs"]]
    sources = {r["key"]:r for r in inputs["queries"]}
    by_ref = {r["canonical_key"][1]:r for r in references}
    for pair in pairs:
        offsets = np.concatenate([np.arange(a,b) for a,b in pair["relative_shift_intervals_samples"]])
        if len(np.unique(offsets)) != pair["distinct_shift_positions"] or len(offsets) != len(np.unique(offsets)):
            raise ValueError("Invalid offset intervals")
        x = native_source(sources[pair["query"]],archive)
        y = screening.reference_data(by_ref[pair["reference"][1]])
        classes, audited, retries, peak = fragmented.classify_lags(x,y,offsets,screening.LEADS,screening.WIDTH)
        pair["fragmented_class_counts"] = np.bincount(classes,minlength=4).tolist()
        pair["direct_checks"],pair["retries"],pair["peak_fragmented_correlation"] = audited,retries,peak
    unresolved = {pair["query"] for pair in pairs}
    return dict(queries=len(queries), references=len(references), compared_pairs=len(queries)*len(references),
                key_by_reference_with_insufficient_support={s["reference"][1]:[p["query"] for p in s["pairs"]] for s in screens},
                queries_without_this_gap=[q["key"] for q in queries if q["key"] not in unresolved],
                pairs=pairs, source_scope=f"{inputs['queries'][0].get('cohort','OSASUD')} quality candidates against 20 Dutch reference files",
                full_recovery_batch_completed=False, strict_admissions_added=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--algorithm",type=Path,default=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py")
    parser.add_argument("--cohort",choices=("APSAA","OSASUD","PHYSIONET_2018"),default="OSASUD")
    parser.add_argument("--apsaa-zip",type=Path,help="Optional copy of the official APSAA ZIP")
    parser.add_argument("--feature-cache",type=Path,help="Local restart directory for checksummed coarse query features")
    args = parser.parse_args()
    inputs=json.loads((HERE/"inputs.json").read_bytes())
    if args.cohort!="OSASUD":
        inputs["queries"]=[s for s in json.loads((HERE/"other_inputs.json").read_bytes()) if s["cohort"]==args.cohort]
    archive=ApsaaArchive(args.apsaa_zip) if args.cohort=="APSAA" else None
    if args.feature_cache:
        args.feature_cache.mkdir(exist_ok=True,parents=True)
    result = compare(inputs,load_algorithm(args.algorithm),archive,args.feature_cache)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("Checked",result["compared_pairs"],"record pairs;",len(result["pairs"]),"with unresolved continuous support.")
