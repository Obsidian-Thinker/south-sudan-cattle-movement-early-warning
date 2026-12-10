#!/usr/bin/env python3
"""Synchronize the pasteable Code Editor script with the versioned run config."""
import argparse
import hashlib
import json
from pathlib import Path
from pyproj import CRS

ROOT = Path(__file__).resolve().parents[1]
START = '// BEGIN GENERATED CONFIG\n'
END = '// END GENERATED CONFIG'


def render(check=False, panel=False):
    path = ROOT / ('gee/state_month_panel.js' if panel else 'gee/environmental_research_v2.js')
    original = path.read_text()
    config = json.loads((ROOT / ('config/panel_study.json' if panel else 'config/research.json')).read_text())
    wkt = (ROOT / 'config/equal_area.wkt').read_text().strip()
    if not CRS.from_wkt(wkt).equals(CRS.from_user_input(config['crs'])):
        raise ValueError('WKT differs from configured CRS')
    before, rest = original.split(START, 1)
    _, after = rest.split(END, 1)
    digest = hashlib.sha256(json.dumps(config, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    experiment = {k: v for k, v in config.items() if k not in ('analysis_date', 'export_folder')}
    experiment_hash = hashlib.sha256(json.dumps(experiment, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    generated = 'var CONFIG = ' + json.dumps(config, indent=2) + ';\n'
    generated += 'var CONFIG_SHA256 = ' + json.dumps(digest) + ';\n'
    generated += 'var EXPERIMENT_SHA256 = ' + json.dumps(experiment_hash) + ';\n'
    # Earth Engine's CRS registry does not resolve EPSG:6933 in this project.
    generated += 'var CRS_WKT = ' + json.dumps(wkt) + ';\n'
    updated = before + START + generated + END + after
    if check:
        return original == updated
    path.write_text(updated)
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--panel', action='store_true')
    args = parser.parse_args()
    if not render(args.check, args.panel):
        parser.exit(1, 'GEE config is stale; run scripts/render_gee_config.py\n')
