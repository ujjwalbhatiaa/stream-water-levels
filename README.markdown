# Stream Water Levels

Summarize irregular sensor readings over a time window. The most recent reading represents the water level only until the next reading or a freshness limit, whichever comes first. Stale time counts as missing, not as zero. This avoids giving a burst of closely spaced readings the same influence as hours of widely spaced readings.

## Try it

Save these synthetic samples as `demo.csv`:

```csv
second,level_cm
0,5
10,20
```

```sh
python waterlevels.py demo.csv --start 0 --stop 25 --max-age 10 --threshold 15
python -m unittest -v
```

The window is `[start, stop)` in seconds on any consistent time axis. The example has 20 covered seconds, 5 missing seconds, a covered-time mean of 12.5 cm, and 10 seconds at or above the threshold. A window with no covered time has `null` mean. Readings must be sorted, with no duplicate timestamps and finite, nonnegative levels. There is no interpolation. This demo is not an alerting or flood forecasting system.

Requires Python 3.9+ and no external packages. Created and tested by an AI assistant for Ujjwal Bhatia's portfolio; the example is synthetic.
