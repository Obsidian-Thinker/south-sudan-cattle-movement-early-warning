#!/usr/bin/env python3
"""Download a pinned official UCDP release and preserve a South Sudan subset.

Bulk downloads are open; the separate UCDP API now requires a token. No API
credentials are requested here. Exact event data remains under data/private/.
"""
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://ucdp.uu.se/downloads/ged/ged261-csv.zip'
VERSION = '26.1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(directory=None):
    directory = Path(directory or ROOT / 'data/private/ucdp')
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    archive = directory / 'ged261-csv.zip'
    manifest_path = directory / 'source_manifest.json'
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        country = directory / 'south_sudan_ged26.1.csv'
        if manifest['archive_sha256'] != sha(archive) or manifest['country_csv_sha256'] != sha(country):
            raise ValueError('Cached UCDP artifacts changed; reconcile rather than overwrite')
        return country, manifest
    # Download to a temporary file so network failure cannot masquerade as a cache.
    if not archive.exists():
        temporary = archive.with_suffix('.zip.part')
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, 'wb') as output, urllib.request.urlopen(URL, timeout=60) as response:
                size = 0
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    if size > 250 * 1024 * 1024:
                        raise ValueError('UCDP archive exceeds the bounded download size')
                    output.write(chunk)
            temporary.rename(archive)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    with zipfile.ZipFile(archive) as package:
        members = [n for n in package.namelist() if n.lower().endswith('.csv')]
        if len(members) != 1:
            raise ValueError('Unexpected UCDP archive structure')
        with package.open(members[0]) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig'))
            fields = reader.fieldnames
            rows = [row for row in reader if row['country'] == 'South Sudan']
    country = directory / 'south_sudan_ged26.1.csv'
    with os.fdopen(os.open(country, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    manifest = {'source': 'UCDP GED', 'version': VERSION, 'url': URL,
                'license': 'CC BY 4.0', 'retrieved_at': datetime.now(timezone.utc).isoformat(),
                'archive_sha256': sha(archive), 'country_csv_sha256': sha(country),
                'country_rows': len(rows)}
    with os.fdopen(os.open(manifest_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
        json.dump(manifest, output, indent=2)
    return country, manifest


if __name__ == '__main__':
    path, manifest = fetch()
    print(json.dumps({'country_csv': str(path), **manifest}, indent=2))
