"""Export an already inventoried external development probe without rewriting it."""
import argparse
import hashlib
from pathlib import Path
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory


def archive(source, output):
    members = verify_inventory(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, output)
    if verify_inventory(output) != members:
        raise ValueError('development probe export member drift')
    return members, hashlib.sha256((output / 'inventory.json').read_bytes()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(archive(args.source.resolve(), args.output.resolve()))
