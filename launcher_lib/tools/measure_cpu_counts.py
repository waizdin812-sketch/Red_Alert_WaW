"""Collect raw CPU0 work counts without a reference machine or score formula.

conda run -n waw2 python -m tools.measure_cpu_counts --output docs/cpu_counts_20261024.json
"""
import argparse
from datetime import datetime
import json
from pathlib import Path

from launcher_lib.utils.cpu_benchmark import measure_cpu0_counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=float, default=0.15)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = measure_cpu0_counts(args.seconds)
    result['recorded_at'] = datetime.now().astimezone().isoformat()
    result['task_order'] = ['combat_640_units', 'pathfinding_256_routes_200x200',
                            'object_access_24576_nodes']
    result['count_definition'] = 'Complete batches finished within the deadline; crossing batch excluded.'
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(output + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
