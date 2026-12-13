"""Offline CLI. There is deliberately no credential loader or network option."""
import argparse
import json

from .preparation import prepare_match


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, help='Approved match-global aliased replay JSON')
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--target', required=True, help='Match-global local participant ID')
    parser.add_argument('--source-alias', required=True)
    parser.add_argument('--output', required=True, help='Existing dedicated empty TEMP directory')
    args = parser.parse_args()
    result = prepare_match(args.source, args.sha256, target_id=args.target,
                           source_alias=args.source_alias, output=args.output)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
