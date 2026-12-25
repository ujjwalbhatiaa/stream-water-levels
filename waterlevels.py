"""Summarize irregular water-level samples without counting stale sensor time."""

import argparse
import csv
import io
import json
import math
from pathlib import Path


def read_csv(text):
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ['second', 'level_cm']:
        raise ValueError('expected CSV header second,level_cm')
    samples = []
    for row in reader:
        try:
            if set(row) != {'second', 'level_cm'}:
                raise ValueError('expected two columns')
            samples.append((int(row['second']), float(row['level_cm'])))
        except (TypeError, ValueError) as exc:
            raise ValueError(f'invalid reading on CSV line {reader.line_num}') from exc
    return samples


def summarize(samples, start, stop, max_age, threshold):
    if any(type(n) is not int for n in (start, stop, max_age)) or start >= stop or max_age < 1:
        raise ValueError('require integer start < stop and positive integer max_age')
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError('threshold must be finite and nonnegative')
    clean = []
    for timestamp, level in samples:
        if type(timestamp) is not int or (clean and clean[-1][0] >= timestamp):
            raise ValueError('timestamps must be strictly increasing integers')
        if not math.isfinite(level) or level < 0:
            raise ValueError('water levels must be finite and nonnegative')
        clean.append((timestamp, level))
    observed = above = 0
    weighted = []
    for index, (timestamp, level) in enumerate(clean):
        next_time = clean[index + 1][0] if index + 1 < len(clean) else stop
        duration = min(stop, next_time, timestamp + max_age) - max(start, timestamp)
        if duration <= 0:
            continue
        observed += duration
        weighted.append((duration, level))
        if level >= threshold:
            above += duration
    window = stop - start
    return {
        'window_seconds': window,
        'covered_seconds': observed,
        'missing_seconds': window - observed,
        'coverage_fraction': observed / window,
        'mean_level_cm': math.fsum(level * (seconds / observed) for seconds, level in weighted)
        if observed else None,
        'seconds_at_or_above_threshold': above,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('samples', type=Path)
    parser.add_argument('--start', required=True, type=int)
    parser.add_argument('--stop', required=True, type=int)
    parser.add_argument('--max-age', required=True, type=int)
    parser.add_argument('--threshold', required=True, type=float)
    args = parser.parse_args()
    try:
        data = read_csv(args.samples.read_text(encoding='utf-8'))
        result = summarize(data, args.start, args.stop, args.max_age, args.threshold)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
