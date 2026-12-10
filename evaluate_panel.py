#!/usr/bin/env python3
"""Fixed exploratory state-month comparison; never an operational forecast trial."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, log_loss, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from research_pipeline import ROOT, digest, file_hash, write_json
from scripts.inspect_climate_panel import inspect, inspect_inventory

HISTORY = [f'history_record_count_{window}m' for window in [1, 3, 12]]
UNCERTAINTY = [f'history_uncertain_months_{window}m' for window in [1, 3, 12]]
WEATHER = ['rainfall_anomaly_z', 'ndvi_anomaly_z']


def threshold(y, probability):
    candidates = sorted(set([0.0, 1.0, *probability]))
    return max(candidates, key=lambda value: (f1_score(y, probability >= value, zero_division=0), value))


def metrics(y, probability, decision):
    bins = np.minimum((probability * 5).astype(int), 4)
    calibration = [{'probability_bin': [i / 5, (i + 1) / 5], 'rows': int(np.sum(bins == i)),
                    'mean_prediction': float(np.mean(probability[bins == i])),
                    'observed_fraction': float(np.mean(y[bins == i]))}
                   for i in range(5) if np.any(bins == i)]
    return {'rows': len(y), 'positive': int(np.sum(y)), 'calibration_bins': calibration,
            'log_loss': float(log_loss(y, probability, labels=[0, 1])),
            'brier': float(brier_score_loss(y, probability)),
            'average_precision': float(average_precision_score(y, probability)),
            'roc_auc': float(roc_auc_score(y, probability)),
            'threshold': float(decision), 'alerts': int(np.sum(probability >= decision)),
            'precision': float(precision_score(y, probability >= decision, zero_division=0)),
            'recall': float(recall_score(y, probability >= decision, zero_division=0)),
            'confusion_matrix_tn_fp_fn_tp': confusion_matrix(y, probability >= decision, labels=[0, 1]).ravel().tolist()}


def row_loss(y, probability):
    probability = np.clip(probability, 1e-15, 1 - 1e-15)
    return -(y * np.log(probability) + (1 - y) * np.log1p(-probability))


def block_interval(frame, group, plan):
    blocks = [part.loss_difference.to_numpy() for _, part in frame.groupby(group)]
    random = np.random.default_rng(plan['random_seed'])
    estimates = [float(np.concatenate([blocks[i] for i in random.integers(0, len(blocks), len(blocks))]).mean())
                 for _ in range(plan['bootstrap_replicates'])]
    return {'clusters': len(blocks), 'percentile_95_interval': np.quantile(estimates, [0.025, 0.975]).tolist(),
            'interpretation': 'Exploratory paired cluster resampling; few/dependent clusters make intervals fragile'}


def evaluate(joined, study, plan):
    data = joined.copy()
    data['calendar_month'] = pd.to_datetime(data.month + '-01').dt.month.astype(str)
    data['split'] = np.select([data.month.lt(study['training_end_exclusive'][:7]),
                               data.month.lt(study['tuning_end_exclusive'][:7])], ['train', 'tune'], default='test')
    for field in HISTORY:
        data[field] = np.log1p(pd.to_numeric(data[field], errors='raise'))
    numeric = HISTORY + UNCERTAINTY + WEATHER
    complete = data[numeric].apply(pd.to_numeric, errors='raise').apply(np.isfinite).all(axis=1)
    accepted = data.quality_ok.eq(1) & complete
    usable = accepted & data.conflict_occurred.isin([0, 1])
    sets = {name: data[usable & data.split.eq(name)] for name in ['train', 'tune', 'test']}
    if any(set(part.conflict_occurred.unique()) != {0, 1} for part in sets.values()):
        raise ValueError('Every common-row split requires both outcomes')
    counts = {}
    for name, part in data.groupby('split'):
        counts[name] = {'total': len(part), 'weather_accepted': int(accepted.loc[part.index].sum()),
                        'common_known': len(sets[name]), 'positive': int(sets[name].conflict_occurred.sum())}
    train, tune, test = [sets[name] for name in ['train', 'tune', 'test']]
    parameters, thresholds = {}, {}
    probabilities = pd.DataFrame(index=data.index)
    for name, columns in [('history', HISTORY + UNCERTAINTY), ('history_weather', numeric)]:
        preprocessing = ColumnTransformer([
            ('numeric', StandardScaler(), columns),
            ('categories', OneHotEncoder(handle_unknown='ignore'), ['state', 'calendar_month'])])
        model = Pipeline([('preprocessing', preprocessing), ('model', LogisticRegression(
            C=plan['regularization_C'], solver=plan['solver'], max_iter=plan['max_iter'],
            class_weight=plan['class_weight'], random_state=plan['random_seed']))])
        model.fit(train, train.conflict_occurred.astype(int))
        probabilities.loc[accepted, name] = model.predict_proba(data[accepted])[:, 1]
        thresholds[name] = threshold(tune.conflict_occurred, probabilities.loc[tune.index, name].to_numpy())
        parameters[name] = {'coefficient': model.named_steps['model'].coef_.tolist(),
                             'intercept': model.named_steps['model'].intercept_.tolist(),
                             'numeric_mean': model.named_steps['preprocessing'].named_transformers_['numeric'].mean_.tolist()}
    prevalence = float(train.conflict_occurred.mean())
    probabilities['prevalence'] = prevalence
    thresholds['prevalence'] = threshold(tune.conflict_occurred, np.repeat(prevalence, len(tune)))
    outcomes = test.conflict_occurred.to_numpy()
    results = {name: metrics(outcomes, probabilities.loc[test.index, name].to_numpy(), thresholds[name])
               for name in ['prevalence', 'history', 'history_weather']}
    comparison = test[['state', 'month']].copy()
    comparison['loss_difference'] = (row_loss(outcomes, probabilities.loc[test.index, 'history_weather'].to_numpy()) -
                                      row_loss(outcomes, probabilities.loc[test.index, 'history'].to_numpy()))
    comparison['quarter'] = pd.to_datetime(comparison.month + '-01').dt.to_period('Q').astype(str)
    sensitivity = {}
    unknown = data[accepted & data.split.eq('test') & data.conflict_occurred.isna()]
    for assignment in [0, 1]:
        indices = test.index.append(unknown.index)
        y = np.concatenate([outcomes, np.repeat(assignment, len(unknown))])
        sensitivity[f'all_uncertain_assigned_{assignment}'] = {
            'rows': len(indices), 'assumed_labels': len(unknown),
            'paired_log_loss_difference': float((row_loss(y, probabilities.loc[indices, 'history_weather'].to_numpy()) -
                                                 row_loss(y, probabilities.loc[indices, 'history'].to_numpy())).mean())}
    report = {'study_sha256': digest(study), 'analysis_plan': plan, 'analysis_sha256': digest(plan),
              'availability': 'retrospective', 'status': 'exploratory_not_operational',
              'coverage': counts, 'training_only_fitted_parameter_sha256': digest(parameters),
              'metrics': results, 'primary_augmented_minus_history_log_loss': float(comparison.loss_difference.mean()),
              'negative_difference_favors': 'history_weather',
              'state_cluster_interval': block_interval(comparison, 'state', plan),
              'quarter_block_sensitivity_interval': block_interval(comparison, 'quarter', plan),
              'by_state_loss_difference': comparison.groupby('state').loss_difference.agg(['count', 'mean']).to_dict('index'),
              'uncertain_label_scenarios_not_ground_truth': sensitivity,
              'limitations': ['Few test positives and states; uncertainty estimates are fragile',
                              'Complete-row selection and reporting changes may bias results',
                              'Retrospective releases do not establish historical availability',
                              'No cattle movement, causality or operational utility established',
                              'Other precision definitions and rolling-origin tests remain follow-up work']}
    predictions = data.loc[accepted, ['state', 'month', 'split', 'conflict_occurred']].join(probabilities)
    return report, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--targets', type=Path, required=True)
    parser.add_argument('--features', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--allow-retrospective', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.allow_retrospective:
        parser.error('Explicit --allow-retrospective is required; this is not a forecast trial')
    study = json.loads((ROOT / 'config/panel_study.json').read_text())
    plan = json.loads((ROOT / 'config/panel_analysis.json').read_text())
    manifest = json.loads(args.targets.with_name('manifest.json').read_text())
    if manifest['study'] != study or manifest['targets_sha256'] != file_hash(args.targets):
        raise ValueError('Target study or snapshot hash mismatch')
    features, metadata, inventory = [pd.read_csv(path) for path in [args.features, args.metadata, args.inventory]]
    coverage = inspect(features, metadata, study)
    coverage['source_inventory'] = inspect_inventory(inventory, study)
    targets = pd.read_csv(args.targets)
    joined = targets.merge(features, on=['state', 'month'], validate='one_to_one', how='outer', indicator=True)
    if not joined['_merge'].eq('both').all() or not joined.target_start.eq(joined.feature_cutoff).all():
        raise ValueError('Target/feature periods do not align')
    hashes = {name: file_hash(path) for name, path in [('targets', args.targets), ('features', args.features),
              ('metadata', args.metadata), ('inventory', args.inventory)]}
    run = digest({'study': study, 'analysis': plan, 'inputs': hashes, 'code': file_hash(Path(__file__))})
    directory = ROOT / 'data/private/panel-evaluation' / run
    directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    report, predictions = evaluate(joined, study, plan)
    prediction_path = directory / 'predictions.csv'
    with os.fdopen(os.open(prediction_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
        predictions.to_csv(output, index=False)
    report.update(run_id=run, input_sha256=hashes, export_coverage=coverage)
    write_json(directory / 'manifest.json', {'study': study, 'analysis': plan, 'inputs': hashes,
               'predictions_sha256': file_hash(prediction_path), 'run_id': run}, private=True)
    write_json(args.output, report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
