"""Patient grade probabilities from independent original-window evidence.

No legacy 70/30 split or old fitted coefficients are imported.  Fitting requires
explicit base-model participant provenance; calibration additionally requires a
frozen method and a disjoint, explicitly named calibration population.  The
OOF plan is metadata only and never launches training or reads outcomes.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math

import numpy as np

from .inference import FEATURE_NAMES, FEATURE_REVISION, severity


REVISION = 'current_window_patient_probability_v1'
FEATURE_SETS = ('ahi_only', 'ahi_count_sleep', 'reliability')
FAMILIES = ('regularized', 'shallow_boosting', 'ordinal_location_scale')


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _person(row):
    person=row.get('canonical_person_id')
    if not isinstance(person,str) or not person:
        raise ValueError('CANONICAL_PERSON_ID_REQUIRED')
    return person


def build_oof_plan(rows, reservation_rows, *, seed=42, expected_shhs2_people=1913):
    """Three fixed outer folds plus two inner fits for strict development.

    Outer fold 0 is the development holdout.  Its evidence comes from outer_0;
    training evidence for probability-method selection comes from inner_1/2,
    whose base models exclude BOTH fold 0 and their own target fold. Thus the
    development patients cannot indirectly influence the training features.
    After method choice, refit probabilities on the three outer OOF outputs.
    Each spec applies to BOTH independent respiratory and sleep base models:
    five pairs = ten base fits, in addition to the final main model pair.
    """
    reserved={_person(r) for r in reservation_rows}
    calibration={_person(r) for r in reservation_rows if r.get('usage_role')=='cp_calibration'}
    explored={_person(r) for r in reservation_rows if r.get('usage_role')=='cp_evaluation'}
    if len(reserved)!=125 or len(calibration)!=100 or len(explored)!=25 or calibration&explored:
        raise ValueError('FIXED_125_RESERVATION_WITH_100_CAL_AND_25_EXPLORED_REQUIRED')
    fit={r: set() for r in ('train','val_cal','val_select')}
    shhs2=set()
    for row in rows:
        role=row.get('usage_role')
        if role not in fit or row.get('status')!='READY':
            continue
        active=row.get('train_eligible') if role=='train' else row.get('eligible')
        if active is not True:
            continue
        person=_person(row)
        if person in reserved or row.get('fitting_prohibited') or row.get('reserved_patient'):
            raise ValueError('RESERVED_PERSON_IN_ACTIVE_BASE_FIT_POPULATION')
        fit[role].add(person)
        if role=='train' and str(row.get('record_id','')).startswith('shhs2-'):
            shhs2.add(person)
    if not all(fit.values()) or any(fit[a]&fit[b] for a,b in
                                   [('train','val_cal'),('train','val_select'),('val_cal','val_select')]):
        raise ValueError('CANONICAL_CURRENT_ROLE_ISOLATION_REQUIRED')
    if expected_shhs2_people is not None and len(shhs2)!=expected_shhs2_people:
        raise ValueError('SHHS2_OOF_POPULATION_CHANGED')
    if len(shhs2)<6:
        raise ValueError('INSUFFICIENT_OOF_PATIENTS')
    ordered=sorted(shhs2)
    rng=np.random.default_rng(seed)
    ordered=[ordered[i] for i in rng.permutation(len(ordered))]
    folds=[set(ordered[i::3]) for i in range(3)]
    specs=[]
    for i in range(3):
        specs.append((f'outer_{i}',folds[i],folds[i], 'outer_oof'))
    for i in (1,2):
        specs.append((f'inner_{i}',folds[0]|folds[i],folds[i], 'strict_development_fit_evidence'))
    models=[]
    for name,excluded,target,purpose in specs:
        models.append(dict(name=name,purpose=purpose,target_people=sorted(target),
                           train_people=sorted(fit['train']-excluded),
                           calibration_people=sorted(fit['val_cal']),
                           selection_people=sorted(fit['val_select']),
                           excluded_people_all_visits=sorted(reserved|excluded),
                           variants=['respiratory','sleep'],
                           old_checkpoint_allowed=False))
    result=dict(schema=REVISION, status='PLAN_ONLY_NOT_TRAINED', seed=seed, folds=3,
                shhs2_oof_people=len(shhs2), target_people=sorted(shhs2),
                fold_people=[sorted(f) for f in folds], development_holdout_fold=0,
                development_fit_sources=['inner_1','inner_2'],
                development_validation_source='outer_0', final_fit_sources=['outer_0','outer_1','outer_2'],
                models=models, extra_base_training_jobs=10,
                calibration_people=sorted(calibration), previously_explored_people=sorted(explored),
                original_current_roles_changed=False, all_visits_excluded_together=True,
                external_or_calibration_outcomes_read=False, label_stratification_used=False)
    result['plan_sha256']=_hash(result)
    return result


def validate_evidence(rows, source_models, *, evidence_type, forbidden_people=()):
    """Verify each patient's two base models excluded that person from all fits.

    This validates explicit metadata supplied by the orchestration layer. Source
    hashes/receipt signatures must additionally be verified by that layer before
    passing it here; a metadata assertion alone is not a cryptographic proof.
    """
    forbidden=set(forbidden_people)
    seen_people=set();seen_records=set()
    if not rows:
        raise ValueError('NONEMPTY_PATIENT_EVIDENCE_REQUIRED')
    required_role='train' if evidence_type=='oof' else 'cp_calibration'
    if evidence_type not in ('oof','independent_calibration'):
        raise ValueError('SUPPORTED_INDEPENDENT_EVIDENCE_TYPE_REQUIRED')
    for row in rows:
        person=_person(row);record=row.get('record_id')
        if (not isinstance(record,str) or not record.startswith('shhs2-')
                or person in seen_people or record in seen_records or person in forbidden):
            raise ValueError('UNIQUE_ALLOWED_SHHS2_PATIENT_EVIDENCE_REQUIRED')
        if row.get('evidence_type')!=evidence_type or row.get('source_role')!=required_role:
            raise ValueError('EVIDENCE_ROLE_MISMATCH')
        if row.get('feature_revision')!=FEATURE_REVISION or set(row.get('features',{}))!=set(FEATURE_NAMES):
            raise ValueError('INFERENCE_ONLY_FEATURE_SCHEMA_REQUIRED')
        values=np.asarray([row['features'][k] for k in FEATURE_NAMES],float)
        if not np.isfinite(values).all():
            raise ValueError('FINITE_PATIENT_FEATURES_REQUIRED')
        ids=row.get('evidence_model_ids',[])
        if len(ids)!=2 or len(set(ids))!=2:
            raise ValueError('INDEPENDENT_RESPIRATORY_AND_SLEEP_IDENTITIES_REQUIRED')
        tasks=set()
        for identity in ids:
            if identity not in source_models:
                raise ValueError('MISSING_BASE_MODEL_PROVENANCE')
            source=source_models[identity]
            if source.get('status')!='FROZEN' or source.get('source_receipts_verified') is not True:
                raise ValueError('FROZEN_VERIFIED_BASE_MODEL_REQUIRED')
            if not source.get('checkpoint_sha256') or source.get('old_checkpoint_loaded') is not False:
                raise ValueError('FRESH_PINNED_BASE_MODEL_REQUIRED')
            touched=set()
            for role in ('train_people','calibration_people','selection_people'):
                if role not in source or not isinstance(source[role],list):
                    raise ValueError('COMPLETE_BASE_MODEL_FIT_PROVENANCE_REQUIRED')
                touched.update(source[role])
            if person in touched:
                raise ValueError('PATIENT_OR_CROSS_VISIT_LEAKAGE_IN_BASE_EVIDENCE')
            if touched&forbidden:
                raise ValueError('PROTECTED_PERSON_USED_BY_BASE_MODEL')
            tasks.add(source.get('task'))
        if tasks!={'respiratory','sleep'}:
            raise ValueError('RESPIRATORY_AND_SLEEP_EVIDENCE_REQUIRED')
        seen_people.add(person);seen_records.add(record)
    return dict(status='PASSED', people=len(seen_people), records=len(rows),
                evidence_type=evidence_type, cross_visit_fit_overlap=0,
                source_models=sorted({x for r in rows for x in r['evidence_model_ids']}))


def _design(features, feature_set):
    if feature_set not in FEATURE_SETS:
        raise ValueError('UNKNOWN_PATIENT_FEATURE_SET')
    rows=[]
    names=['log1p_ahi','ahi_hinge5','ahi_hinge15','ahi_hinge30']
    extra=[]
    if feature_set in ('ahi_count_sleep','reliability'):
        extra=['event_count','predicted_sleep_hours']
    if feature_set=='reliability':
        extra += [x for x in FEATURE_NAMES if x not in ('ahi','event_count','predicted_sleep_hours')]
    names+=extra
    for f in features:
        ahi=float(f['ahi'])
        severity(ahi)
        z=math.log1p(ahi)
        row=[z]+[max(z-math.log1p(t),0.) for t in (5,15,30)]
        row += [float(f[name]) for name in extra]
        rows.append(row)
    result=np.asarray(rows,float).reshape(len(rows),len(names))
    if not np.isfinite(result).all():
        raise ValueError('FINITE_DESIGN_REQUIRED')
    return result,names


def _softmax(logits):
    shifted=logits-np.max(logits,axis=1,keepdims=True)
    exp=np.exp(shifted)
    return exp/exp.sum(1,keepdims=True)


def _ordinal_prob(theta,x):
    from scipy.special import expit
    d=x.shape[1]
    beta,gamma=theta[:d],theta[d:2*d]
    cuts=np.r_[theta[2*d],theta[2*d]+np.cumsum(np.logaddexp(0.,theta[2*d+1:]))]
    location=x@beta
    scale=np.exp(np.clip(x@gamma,-3.,3.))
    cumulative=expit((cuts[None,:]-location[:,None])/scale[:,None])
    probs=np.diff(np.c_[np.zeros(len(x)),cumulative,np.ones(len(x))],axis=1)
    probs=np.clip(probs,1e-12,1.)
    return probs/probs.sum(1,keepdims=True)


def _raw_logits(model,x):
    kind=model['family']
    if kind=='regularized':
        return x@np.asarray(model['coef']).T+np.asarray(model['intercept'])
    if kind=='ordinal_location_scale':
        return np.log(_ordinal_prob(np.asarray(model['theta']),x))
    if kind=='shallow_boosting':
        # sklearn trees route float32 predictors even when fit receives float64.
        x=np.asarray(x,dtype=np.float32)
        result=np.broadcast_to(np.log(np.asarray(model['class_prior'])),(len(x),4)).copy()
        for stage in model['trees']:
            for cls,tree in enumerate(stage):
                nodes=np.zeros(len(x),dtype=int)
                left,right,feature,threshold,value=[np.asarray(tree[k]) for k in ('left','right','feature','threshold','value')]
                while True:
                    active=left[nodes]!=-1
                    if not active.any():break
                    ix=np.flatnonzero(active);current=nodes[ix]
                    nodes[ix]=np.where(x[ix,feature[current].astype(int)]<=threshold[current],left[current],right[current]).astype(int)
                result[:,cls]+=model['learning_rate']*value[nodes]
        return result
    raise ValueError('UNKNOWN_MODEL_FAMILY')


def fit_probability(rows, source_models, *, feature_set='ahi_only', family='regularized',
                    c=1.0, forbidden_people=(), method_selection_receipt=None):
    """Fit one candidate/refit using audited OOF data only, never final CAL.

    All feature sets use the identical AHI hinge basis and train-fitted scaling.
    The caller performs method selection on strict development evidence. A final
    fit requires that frozen selection receipt before independent calibration.
    """
    from scipy.optimize import minimize
    if len(set(forbidden_people)) != 125 or len(forbidden_people) != 125:
        raise ValueError('EXPLICIT_125_PROTECTED_PEOPLE_REQUIRED_FOR_PROBABILITY_FIT')
    audit=validate_evidence(rows,source_models,evidence_type='oof',forbidden_people=forbidden_people)
    if family not in FAMILIES or not math.isfinite(float(c)) or c<=0:
        raise ValueError('VALID_FIXED_MODEL_CONFIGURATION_REQUIRED')
    y=np.asarray([severity(r['reference_ahi']) for r in rows],int)
    if set(y)!={0,1,2,3}:
        raise ValueError('ALL_FOUR_GRADES_REQUIRED_IN_PROBABILITY_TRAINING')
    x,names=_design([r['features'] for r in rows],feature_set)
    mean=x.mean(0);std=np.maximum(x.std(0),1e-6);z=(x-mean)/std
    model=dict(schema=REVISION,status='FITTED_NOT_CALIBRATED',family=family,feature_set=feature_set,
               feature_revision=FEATURE_REVISION,design_names=names,mean=mean.tolist(),std=std.tolist(),
               regularization_c=float(c),class_order=[0,1,2,3],temperature=1.,
               fit_people=sorted({_person(r) for r in rows}), fit_records=sorted(r['record_id'] for r in rows),
               protected_people=sorted(forbidden_people),
               source_model_checkpoint_pins={key:source_models[key]['checkpoint_sha256'] for key in audit['source_models']},
               evidence_audit=audit,method_selection_receipt=copy.deepcopy(method_selection_receipt),
               calibration_people=[], calibration_used_for_model_selection=False)
    if family=='regularized':
        from sklearn.linear_model import LogisticRegression
        import warnings
        from sklearn.exceptions import ConvergenceWarning
        with warnings.catch_warnings():
            warnings.simplefilter('error',ConvergenceWarning)
            estimator=LogisticRegression(C=c,solver='lbfgs',max_iter=2000,random_state=42).fit(z,y)
        model.update(coef=estimator.coef_.tolist(),intercept=estimator.intercept_.tolist())
    elif family=='shallow_boosting':
        from sklearn.ensemble import GradientBoostingClassifier
        estimator=GradientBoostingClassifier(n_estimators=100,learning_rate=.05,max_depth=2,
                    min_samples_leaf=max(2,min(20,len(rows)//10)),random_state=42).fit(z,y)
        trees=[]
        for stage in estimator.estimators_:
            stage_trees=[]
            for tree in stage:
                t=tree.tree_
                stage_trees.append(dict(left=t.children_left.tolist(),right=t.children_right.tolist(),
                    feature=t.feature.tolist(),threshold=t.threshold.tolist(),value=t.value.reshape(-1).tolist()))
            trees.append(stage_trees)
        model.update(trees=trees,learning_rate=.05,class_prior=estimator.init_.class_prior_.tolist())
        if not np.allclose(_softmax(_raw_logits(model,z)),estimator.predict_proba(z),rtol=1e-9,atol=1e-10):
            raise ValueError('SERIALIZED_BOOSTING_PREDICTIONS_DIFFER')
    else:
        d=z.shape[1];cdf=np.cumsum(np.bincount(y,minlength=4))/len(y)
        cuts=np.log(cdf[:3]/(1-cdf[:3]));theta=np.zeros(2*d+3)
        theta[2*d]=cuts[0];theta[2*d+1:]=np.log(np.expm1(np.maximum(np.diff(cuts),1e-3)))
        def objective(t):
            p=_ordinal_prob(t,z)
            return -np.log(p[np.arange(len(y)),y]).mean()+np.dot(t[:2*d],t[:2*d])/(2*c*len(y))
        fitted=minimize(objective,theta,method='L-BFGS-B',options={'maxiter':1000,'ftol':1e-10})
        if not fitted.success or not np.isfinite(fitted.x).all():
            raise ValueError('ORDINAL_OPTIMIZER_DID_NOT_CONVERGE:'+str(fitted.message))
        model.update(theta=fitted.x.tolist(),optimization_objective=float(fitted.fun))
    model['fit_sha256']=_hash(model)
    return model


def strict_development_receipt(training_rows, development_rows, source_models, *,
                               forbidden_people, chosen_configuration):
    """Freeze an already selected method after checking two-level independence.

    The chosen configuration must have been selected using ONLY the supplied
    development evidence. This function audits populations and model provenance;
    the caller retains the candidate-score table alongside this receipt.
    """
    if len(set(forbidden_people))!=125 or len(forbidden_people)!=125:
        raise ValueError('EXPLICIT_125_PROTECTED_PEOPLE_REQUIRED')
    train_people={_person(r) for r in training_rows}
    dev_people={_person(r) for r in development_rows}
    if not train_people or not dev_people or train_people&dev_people:
        raise ValueError('STRICT_DEVELOPMENT_HOLDOUT_REQUIRED')
    train_audit=validate_evidence(training_rows,source_models,evidence_type='oof',
                                  forbidden_people=set(forbidden_people)|dev_people)
    dev_audit=validate_evidence(development_rows,source_models,evidence_type='oof',
                                forbidden_people=forbidden_people)
    if (chosen_configuration.get('family') not in FAMILIES
            or chosen_configuration.get('feature_set') not in FEATURE_SETS
            or float(chosen_configuration.get('regularization_c',0))<=0):
        raise ValueError('EXPLICIT_CHOSEN_CONFIGURATION_REQUIRED')
    result=dict(status='FROZEN',strict_development_verified=True,
                selection_people=sorted(dev_people),training_people=sorted(train_people),
                training_evidence_audit=train_audit,development_evidence_audit=dev_audit,
                chosen_configuration=dict(chosen_configuration),final_calibration_used=False,
                training_evidence_sha256=_hash(training_rows),development_evidence_sha256=_hash(development_rows))
    result['receipt_sha256']=_hash(result)
    return result


def _validate_model(model):
    if model.get('schema')!=REVISION or model.get('class_order')!=[0,1,2,3]:
        raise ValueError('FROZEN_PATIENT_MODEL_SCHEMA_REQUIRED')
    raw=copy.deepcopy(model)
    if raw.get('status')=='CALIBRATED':
        digest=raw.pop('calibrated_sha256',None)
        if digest!=_hash(raw):raise ValueError('CALIBRATED_MODEL_CHANGED')
    elif raw.get('status')=='FITTED_NOT_CALIBRATED':
        digest=raw.pop('fit_sha256',None)
        if digest!=_hash(raw):raise ValueError('FITTED_MODEL_CHANGED')
    else:raise ValueError('FITTED_OR_CALIBRATED_MODEL_REQUIRED')


def predict_probabilities(model, features):
    _validate_model(model)
    x,names=_design(features,model['feature_set'])
    if names!=model['design_names']:
        raise ValueError('DESIGN_SCHEMA_CHANGED')
    if not len(x):return np.empty((0,4))
    z=(x-np.asarray(model['mean']))/np.asarray(model['std'])
    return _softmax(_raw_logits(model,z)/float(model['temperature']))


def calibrate_probability(model, rows, source_models, *, expected_people):
    """One scalar temperature, fit only after fixed method selection.

    ``expected_people`` must be the frozen final calibration list, not a sample
    selected by class, result, availability, or confidence. It must contain the
    complete approved 100-person population, including during synthetic QA.
    """
    from scipy.optimize import minimize_scalar
    _validate_model(model)
    if model['status']!='FITTED_NOT_CALIBRATED':
        raise ValueError('CALIBRATION_MAY_NOT_BE_REUSED_FOR_RESELECTION')
    selection=model.get('method_selection_receipt')
    if (not isinstance(selection,dict) or selection.get('status')!='FROZEN'
            or selection.get('strict_development_verified') is not True
            or selection.get('final_calibration_used') is not False):
        raise ValueError('FROZEN_METHOD_SELECTION_BEFORE_FINAL_CALIBRATION_REQUIRED')
    proof=dict(selection);digest=proof.pop('receipt_sha256',None)
    if digest!=_hash(proof):
        raise ValueError('METHOD_SELECTION_RECEIPT_CHANGED')
    if selection.get('chosen_configuration')!={key:model[key] for key in ('family','feature_set','regularization_c')}:
        raise ValueError('CALIBRATION_METHOD_DIFFERS_FROM_FROZEN_SELECTION')
    expected=set(expected_people)
    if len(expected)!=100 or len(expected_people)!=100 or {_person(r) for r in rows}!=expected:
        raise ValueError('EXACT_PREDECLARED_CALIBRATION_POPULATION_REQUIRED')
    if expected&(set(model['fit_people'])|set(selection.get('selection_people',[]))):
        raise ValueError('CALIBRATION_OVERLAPS_PROBABILITY_FIT_OR_SELECTION')
    if not expected <= set(model['protected_people']):
        raise ValueError('FINAL_CALIBRATION_WAS_NOT_PROTECTED_DURING_OOF_TRAINING')
    audit=validate_evidence(rows,source_models,evidence_type='independent_calibration')
    # Excluding each calibration patient from their own source model is not
    # enough: no member of the protected pool may influence ANY such model.
    protected=set(model['protected_people'])
    for identity in audit['source_models']:
        source=source_models[identity]
        touched=set().union(*(set(source[key]) for key in
                             ('train_people','calibration_people','selection_people')))
        if touched & protected:
            raise ValueError('PROTECTED_PERSON_USED_BY_CALIBRATION_SOURCE_MODEL')
    y=np.asarray([severity(r['reference_ahi']) for r in rows],int)
    x,_=_design([r['features'] for r in rows],model['feature_set'])
    z=(x-np.asarray(model['mean']))/np.asarray(model['std'])
    logits=_raw_logits(model,z)
    def nll(log_temperature):
        p=_softmax(logits/math.exp(float(log_temperature)))
        return float(-np.log(np.clip(p[np.arange(len(y)),y],1e-15,1.)).mean())
    fitted=minimize_scalar(nll,bounds=(math.log(.1),math.log(10.)),method='bounded',options={'xatol':1e-9})
    if not fitted.success or not math.isfinite(float(fitted.fun)):
        raise ValueError('TEMPERATURE_CALIBRATION_FAILED')
    result=copy.deepcopy(model)
    result.update(status='CALIBRATED',temperature=math.exp(float(fitted.x)),calibration_people=sorted(expected),
                  calibration_audit=audit,calibration_nll=float(fitted.fun),
                  calibration_reference='official_ahi_a0h3a_grade')
    result['calibrated_sha256']=_hash(result)
    return result


def attach_probabilities(point, probabilities):
    result=copy.deepcopy(point)
    if point.get('status')!='SUCCESS' or point.get('predicted_ahi') is None:
        result.update(grade_probabilities=None,original_grade_confidence=None,
                      probability_argmax_grade=None,grade_disagreement=None,review_required=True)
        return result
    p=np.asarray(probabilities,float)
    if p.shape!=(4,) or not np.isfinite(p).all() or np.any(p<0) or not np.isclose(p.sum(),1.,atol=1e-8):
        raise ValueError('FOUR_VALID_GRADE_PROBABILITIES_REQUIRED')
    original=severity(point['predicted_ahi'])
    if point.get('original_grade')!=original:
        raise ValueError('ORIGINAL_AHI_GRADE_MISMATCH')
    predicted=int(p.argmax())
    result.update(grade_probabilities=p.tolist(),original_grade_confidence=float(p[original]),
                  probability_argmax_grade=predicted,grade_disagreement=predicted!=original)
    return result


def _reliability(scores, correct, bins=10):
    ids=np.minimum((np.asarray(scores)*bins).astype(int),bins-1)
    result=[]
    for b in range(bins):
        mask=ids==b
        result.append(dict(lower=b/bins,upper=(b+1)/bins,n=int(mask.sum()),
                           mean_probability=float(np.mean(np.asarray(scores)[mask])) if mask.any() else None,
                           observed_frequency=float(np.mean(np.asarray(correct)[mask])) if mask.any() else None))
    return result


def evaluate_probabilities(rows, probabilities, *, scope, review_fractions=(0.,.1,.2,.3)):
    """Probabilistic scores and review risk of the UNCHANGED AHI grade.

    This is conditional on valid point outputs. Always accompany it with
    inference.evaluate_points to retain failed predictions in cohort reporting.
    """
    if not scope or not rows:
        raise ValueError('EXPLICIT_EVALUATION_SCOPE_AND_ROWS_REQUIRED')
    ids=[r['record_id'] for r in rows]
    if len(ids)!=len(set(ids)) or len({_person(r) for r in rows})!=len(rows):
        raise ValueError('ONE_RECORD_PER_PATIENT_REQUIRED_FOR_PATIENT_PROBABILITY_EVALUATION')
    p=np.asarray(probabilities,float)
    if p.shape!=(len(rows),4) or not np.isfinite(p).all() or np.any(p<0) or not np.allclose(p.sum(1),1.):
        raise ValueError('VALID_FOUR_CLASS_PROBABILITIES_REQUIRED')
    y=np.asarray([severity(r['reference_ahi']) for r in rows])
    grades=np.asarray([severity(r['features']['ahi']) for r in rows])
    confidence=p[np.arange(len(rows)),grades]
    correct=grades==y
    # Fixed identifier hashes avoid changing tied-score ordering across methods.
    tie=np.asarray([hashlib.sha256(x.encode()).hexdigest() for x in ids])
    order=np.lexsort((tie,confidence))
    reviews=[]
    for fraction in review_fractions:
        if not 0<=fraction<1:raise ValueError('REVIEW_FRACTION_OUT_OF_RANGE')
        reviewed=int(math.ceil(len(rows)*fraction));kept=order[reviewed:]
        reviews.append(dict(requested_review_fraction=float(fraction),reviewed=reviewed,
            automated=len(kept),automatic_fraction=len(kept)/len(rows),
            grading_error_rate=float(np.mean(~correct[kept])) if len(kept) else None,
            ranking='ascending probability of original AHI grade; SHA256 record id tie break'))
    return dict(scope=scope,patients=len(rows),conditional_on_valid_point_prediction=True,
                brier=float(np.mean(np.sum((p-np.eye(4)[y])**2,axis=1))),
                nll=float(-np.log(np.clip(p[np.arange(len(rows)),y],1e-15,1.)).mean()),
                original_grade_accuracy=float(correct.mean()),
                probability_argmax_accuracy=float(np.mean(p.argmax(1)==y)),
                disagreement_fraction=float(np.mean(p.argmax(1)!=grades)),
                original_grade_reliability=_reliability(confidence,correct),
                per_class_reliability={str(c):_reliability(p[:,c],y==c) for c in range(4)},
                review_results=reviews,
                per_reference_grade={str(c):dict(n=int(np.sum(y==c)),
                    original_grade_error=float(np.mean(~correct[y==c])) if np.any(y==c) else None)
                    for c in range(4)})
