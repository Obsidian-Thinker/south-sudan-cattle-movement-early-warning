#!/usr/bin/env python3
"""Build a precision-aware research target panel, never cattle-movement labels.

UCDP records are evidence of recorded lethal organized violence, not evidence of
pastoral movement. Unknown/aggregated dates and locations must not become clean
negative labels. No model accuracy is estimated by this preparatory command.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from research_pipeline import ROOT, digest, file_hash, write_json
from scripts.fetch_ucdp import fetch

STUDY_PATH = ROOT / 'config/panel_study.json'
STATE_MAP = {
    'Central Equatoria state': 'Central Equatoria', 'East Equatoria state': 'Eastern Equatoria',
    'West Equatoria state': 'Western Equatoria', 'Jonglei state': 'Jonglei',
    'Unity state': 'Unity', 'Upper Nile state': 'Upper Nile', 'Lakes state': 'Lakes',
    'Warap state': 'Warrap', 'North Bahr-al-Ghazal state': 'Northern Bahr el Ghazal',
    'West Bahr-al-Ghazal state': 'Western Bahr el Ghazal'
}


def make_targets(events, study):
    required = ['id', 'country', 'year', 'adm_1', 'date_start', 'date_end', 'date_prec',
                'where_prec', 'event_clarity', 'type_of_violence']
    if set(required) - set(events) or events.empty:
        raise ValueError('Missing or empty UCDP schema')
    events = events.copy()
    if not events.country.eq(study['country']).all() or events.id.duplicated().any():
        raise ValueError('Wrong country or duplicate source event IDs')
    if not events.type_of_violence.isin([1, 2, 3]).all():
        raise ValueError('Unknown UCDP violence type')
    if not (events.date_prec.isin([1, 2, 3, 4, 5]).all() and
            events.where_prec.isin([1, 2, 3, 4, 5, 6, 7]).all() and
            events.event_clarity.isin([1, 2]).all()):
        raise ValueError('Invalid UCDP precision or clarity codes')
    events['start_date'] = pd.to_datetime(events.date_start, format='mixed', errors='raise')
    events['end_date'] = pd.to_datetime(events.date_end, format='mixed', errors='raise')
    if not events.start_date.le(events.end_date).all():
        raise ValueError('Reversed event date interval')
    events['state'] = events.adm_1.map(STATE_MAP)
    unknown = events.loc[events.adm_1.notna() & events.state.isna(), 'adm_1'].unique()
    if len(unknown):
        raise ValueError('Unmapped source states: ' + ', '.join(map(str, unknown)))
    events['start_month'] = events.start_date.dt.to_period('M')
    events['end_month'] = events.end_date.dt.to_period('M')
    same_month = events.start_month.eq(events.end_month)
    same_day = events.start_date.eq(events.end_date)
    # Date precision 4 may still establish the month; a multi-month interval cannot.
    events['eligible'] = (same_month & events.date_prec.le(4) & events.state.notna() &
                          events.where_prec.le(study['where_precision_max']) &
                          events.event_clarity.eq(study['event_clarity']))
    strict = events.date_prec.eq(1) & events.where_prec.eq(1) & same_day
    annual = []
    for year, part in events.groupby('year'):
        annual.append({'year': int(year), 'source_records': len(part),
                       'exact_day_and_location': int(strict.loc[part.index].sum()),
                       'eligible_state_month_records': int(part.eligible.sum())})
    # Include a preceding year so all main-study history features are observed.
    start = pd.Timestamp(study['start']) - pd.DateOffset(years=1)
    end = pd.Timestamp(study['end_exclusive']) - pd.Timedelta(days=1)
    months = pd.period_range(start, end, freq='M')
    index = pd.MultiIndex.from_product([study['states'], months], names=['state', 'month'])
    panel = pd.DataFrame(index=index).reset_index()
    positive, uncertain = {}, {}
    for event in events.itertuples():
        if event.end_month < months[0] or event.start_month > months[-1]:
            continue
        if event.eligible:
            positive.setdefault((event.state, event.start_month), []).append(str(event.id))
        else:
            # Weak geography is uncertain across all states, never a precise point.
            affected_states = ([event.state] if pd.notna(event.state) and
                               event.where_prec <= study['where_precision_max'] else study['states'])
            for month in pd.period_range(max(event.start_month, months[0]), min(event.end_month, months[-1]), freq='M'):
                for state in affected_states:
                    uncertain.setdefault((state, month), []).append(str(event.id))
    keys = list(zip(panel.state, panel.month))
    panel['eligible_record_count'] = [len(positive.get(key, [])) for key in keys]
    panel['uncertain_record_count'] = [len(uncertain.get(key, [])) for key in keys]
    panel['target_event_ids'] = ['|'.join(sorted(positive.get(key, []))) for key in keys]
    panel['conflict_occurred'] = np.where(panel.eligible_record_count.gt(0), 1.0,
                                        np.where(panel.uncertain_record_count.gt(0), np.nan, 0.0))
    panel['label_status'] = np.select([panel.eligible_record_count.gt(0), panel.uncertain_record_count.gt(0)],
                                      ['recorded_event', 'uncertain'], default='no_qualifying_record')
    panel = panel.sort_values(['state', 'month']).reset_index(drop=True)
    for window in [1, 3, 12]:
        panel[f'history_record_count_{window}m'] = panel.groupby('state').eligible_record_count.transform(
            lambda series: series.shift(1).rolling(window, min_periods=window).sum())
        panel[f'history_uncertain_months_{window}m'] = panel.groupby('state').uncertain_record_count.transform(
            lambda series: series.gt(0).shift(1).rolling(window, min_periods=window).sum())
    panel = panel[panel.month >= pd.Period(study['start'], freq='M')].copy()
    panel['target_start'] = panel.month.dt.to_timestamp().dt.strftime('%Y-%m-%d')
    panel['target_end'] = (panel.month + 1).dt.to_timestamp().dt.strftime('%Y-%m-%d')
    panel['split'] = np.select([panel.target_start < study['training_end_exclusive'],
                                panel.target_start < study['tuning_end_exclusive']], ['train', 'tune'], default='test')
    panel['month'] = panel.month.astype(str)
    report = {'source': 'UCDP GED', 'version': study['event_version'], 'source_records': len(events),
              'study_id': study['study_id'], 'study_sha256': digest(study),
              'state_month_rows': len(panel), 'states': len(study['states']), 'annual_feasibility': annual,
              'split_counts': {}, 'forecast_metrics': None,
              'target_interpretation': 'Recorded lethal organized violence; not cattle movement or all violence',
              'negative_interpretation': 'No qualifying record, not verified peace',
              'availability': 'Retrospective release; not available as-is at historical issue dates'}
    for split, part in panel.groupby('split', sort=False):
        report['split_counts'][split] = {'rows': len(part),
                                        'positive': int(part.conflict_occurred.eq(1).sum()),
                                        'no_qualifying_record': int(part.conflict_occurred.eq(0).sum()),
                                        'uncertain': int(part.conflict_occurred.isna().sum())}
    return panel, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, help='Pinned South Sudan CSV; default fetches/verifies official cache')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(argv)
    study = json.loads(STUDY_PATH.read_text())
    try:
        path, source = fetch()
        if args.input:
            path = args.input
            if file_hash(path) != source['country_csv_sha256']:
                raise ValueError('Input differs from the pinned source manifest')
        panel, report = make_targets(pd.read_csv(path), study)
        run = digest({'study': study, 'source_sha256': file_hash(path)})
        directory = ROOT / 'data/private/research-panel' / run
        directory.mkdir(parents=True, exist_ok=False, mode=0o700)
        target = directory / 'targets.csv'
        with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
            panel.to_csv(output, index=False)
        manifest = {'study': study, 'source': source, 'source_sha256': file_hash(path),
                    'targets_sha256': file_hash(target), 'run_id': run}
        write_json(directory / 'manifest.json', manifest, private=True)
        report['source_sha256'] = file_hash(path)
        report['targets_sha256'] = file_hash(target)
        write_json(args.report, report)
        print(json.dumps({'targets': str(target), 'report': report}, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f'Research panel stopped: {exc}\n')


if __name__ == '__main__':
    main()
