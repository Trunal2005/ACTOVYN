"""Create a consistent ACTOVYN recovery copy in a new private directory."""

import argparse
from contextlib import closing
from hashlib import file_digest
import json
from pathlib import Path
import re
import shutil
import sqlite3

DATABASE = 'knowledge.sqlite3'
RECEIPT = 'backup.json'
DOCUMENTS = ('pdf', 'docx', 'txt', 'md', 'csv', 'xlsx')


def local_path(path: Path, *, directory=False):
    if path.is_symlink() or path.is_junction() or (not path.is_dir() if directory else not path.is_file()):
        raise ValueError(f'Expected a regular {"directory" if directory else "file"} at {path}.')
    return path


def hash_file(path: Path):
    with local_path(path).open('rb') as file:
        return file_digest(file, 'sha256').hexdigest()


def open_existing(path: Path, mode: str):
    return sqlite3.connect(local_path(path).as_uri() + '?mode=' + mode, uri=True, timeout=5)


def validated_rows(snapshot: sqlite3.Connection):
    if snapshot.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('SQLite integrity check failed.')
    if snapshot.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('SQLite foreign-key check failed.')
    return snapshot.execute(
        'SELECT id,digest,bytes FROM sources WHERE kind IN (?,?,?,?,?,?) ORDER BY id',
        DOCUMENTS,
    ).fetchall()


def copy_originals(source: Path, target: Path, rows):
    originals = local_path(source / 'originals', directory=True)
    target.mkdir()
    for identifier, digest, size in rows:
        if not re.fullmatch(r'[0-9a-f]{32}', identifier):
            raise ValueError('Invalid original-document identifier in database.')
        filename = identifier + '.blob'
        original = local_path(originals / filename)
        copied = target / filename
        shutil.copyfile(original, copied)
        if copied.stat().st_size != size or hash_file(copied) != digest:
            raise ValueError(f'Original document does not match its stored fingerprint: {identifier}.')


def copy_snapshot(source: Path, destination: Path, *, restore=False):
    source = local_path(source, directory=True).resolve()
    destination = destination.absolute()
    resolved = destination.resolve()
    if source == resolved or source in resolved.parents or resolved in source.parents:
        raise ValueError('Use distinct, non-overlapping knowledge and recovery directories.')
    original_db = source / DATABASE
    if restore:
        manifest = json.loads(local_path(source / RECEIPT).read_text(encoding='utf-8'))
        if manifest.get('format') != 1 or hash_file(original_db) != manifest.get('database_sha256'):
            raise ValueError('Recovery snapshot is incomplete or its SQLite fingerprint changed.')

    destination.mkdir(exist_ok=False)
    copied_db = destination / DATABASE
    # Use one connection to freeze cooperating writers and another to read the
    # committed SQLite snapshot. Document publish and GC use the same write lock.
    with closing(open_existing(original_db, 'rw')) as guard:
        guard.execute('BEGIN IMMEDIATE')
        with closing(open_existing(original_db, 'ro')) as live, closing(sqlite3.connect(copied_db)) as snapshot:
            if restore and hash_file(original_db) != manifest['database_sha256']:
                raise ValueError('Recovery snapshot changed during restore.')
            if restore and (source / (DATABASE + '-wal')).exists():
                raise ValueError('Use an inactive recovery snapshot without a WAL file.')
            live.backup(snapshot)
            rows = validated_rows(snapshot)
            if restore and len(rows) != manifest.get('originals'):
                raise ValueError('Recovery snapshot original count changed.')
            copy_originals(source, destination / 'originals', rows)
            snapshot.execute('PRAGMA journal_mode=DELETE')
    receipt = {'format': 1, 'database_sha256': hash_file(copied_db), 'originals': len(rows)}
    with (destination / RECEIPT).open('x', encoding='utf-8') as file:
        json.dump(receipt, file, indent=2)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('backup', 'restore'))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    try:
        receipt = copy_snapshot(args.source, args.destination, restore=args.operation == 'restore')
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f'Recovery copy failed: {error}\nA new output folder without backup.json is incomplete.\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
