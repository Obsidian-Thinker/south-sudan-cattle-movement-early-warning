#!/usr/bin/env python3
"""Compare every exported raster band with CSV samples; optionally plot diagnostics.

Requires optional rasterio (and matplotlib only with --figure). Core CSV commands
do not depend on these packages. This checks agreement, not scientific validity.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_pipeline import file_hash, write_json


def verify(raster, samples):
    frame = pd.read_csv(samples)
    with rasterio.open(raster) as source:
        if source.crs.to_epsg() != 6933 or source.res != (5000, 5000):
            raise ValueError('Unexpected raster CRS or pixel resolution')
        if not all(source.descriptions) or set(source.descriptions) - set(frame):
            raise ValueError('Raster bands must have matching CSV columns')
        x, y = Transformer.from_crs(4326, source.crs, always_xy=True).transform(
            frame.longitude.to_numpy(), frame.latitude.to_numpy())
        rows, columns = rasterio.transform.rowcol(source.transform, x, y)
        rows, columns = np.asarray(rows), np.asarray(columns)
        if ((rows < 0) | (rows >= source.height) | (columns < 0) | (columns >= source.width)).any():
            raise ValueError('CSV coordinate outside raster')
        center_x, center_y = rasterio.transform.xy(source.transform, rows, columns)
        if not (np.allclose(x, center_x, atol=0.1, rtol=0) and
                np.allclose(y, center_y, atol=0.1, rtol=0)):
            raise ValueError('CSV coordinates are not raster cell centers')
        checks = {}
        for band, name in enumerate(source.descriptions, 1):
            raster_values = source.read(band)[rows, columns]
            csv_values = pd.to_numeric(frame[name], errors='raise').to_numpy()
            csv_missing = ~np.isfinite(csv_values) | (csv_values == source.nodata)
            raster_missing = ~np.isfinite(raster_values) | (raster_values == source.nodata)
            comparable = ~csv_missing & ~raster_missing
            matches = (np.array_equal(csv_missing, raster_missing) and
                       np.allclose(csv_values[comparable], raster_values[comparable], atol=1e-5, rtol=1e-5))
            checks[name] = {'comparable_rows': int(comparable.sum()), 'matches': bool(matches)}
        report = {'raster_sha256': file_hash(raster), 'samples_sha256': file_hash(samples),
                  'sample_rows': len(frame), 'width': source.width, 'height': source.height,
                  'bands': source.count, 'crs': str(source.crs),
                  'affine': list(source.transform)[:6], 'nodata': source.nodata,
                  'csv_raster_checks': checks}
    if not all(check['matches'] for check in checks.values()):
        raise ValueError('Raster/CSV mismatch: ' + json.dumps(report))
    return report


def plot(raster, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    if output.exists():
        raise FileExistsError(output)
    with rasterio.open(raster) as source:
        extent = [source.bounds.left / 1000, source.bounds.right / 1000,
                  source.bounds.bottom / 1000, source.bounds.top / 1000]
        figure, axes = plt.subplots(1, 3, figsize=(12, 5), layout='constrained')
        for axis, name, title, color in zip(axes,
                ['resource_suitability', 'resource_stress', 'quality_ok'],
                ['Resource suitability\nUncalibrated weighted index',
                 'Environmental stress\nSeasonal deficit index',
                 'Quality accepted\n0 = withheld; 1 = accepted'],
                ['viridis', 'magma', 'cividis']):
            values = source.read(source.descriptions.index(name) + 1, masked=True)
            artist = axis.imshow(values, extent=extent, origin='upper', cmap=color, vmin=0, vmax=1)
            axis.set_title(title, fontsize=10)
            axis.set_xlabel('Easting (km, EPSG:6933)')
            figure.colorbar(artist, ax=axis, shrink=0.65, label='Index')
        axes[0].set_ylabel('Northing (km)')
        figure.suptitle('South Sudan · retrospective cutoff 1 October 2024\n'
                         'Environmental diagnostics only; no validated cattle movement or conflict probabilities', fontsize=12)
        output.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(output, dpi=180)
        plt.close(figure)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raster', type=Path, required=True)
    parser.add_argument('--samples', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--figure', type=Path)
    args = parser.parse_args()
    report = verify(args.raster, args.samples)
    write_json(args.output, report)
    if args.figure:
        plot(args.raster, args.figure)
    print(json.dumps({'report': str(args.output), 'bands_matched': report['bands']}))
