# Can a reader reproduce the result?

The [comparison register](comparators.json) sets out one task for each of 29 public original projects as at 2 January 2027. Each record links to an alternative tool or reference method and specifies the task, outcome and limits of comparison. Five projects have paired results here. The remaining 24 entries are evaluation designs. The register contains no user trials or market rankings.

## What the first runs showed

The [recorded observations](results.json) preserve the input seed, exact source revisions, package versions and individual timings. The clean synthetic examples include no source collection or account credentials.

| Test | Result | How to interpret it |
|---|---|---|
| Circular coherence | The weighted result agreed with repeated observations in SciPy within 2.3 × 10⁻¹⁶. | Integer weights specify repetition counts. Multiplying every weight by the same factor, from 10⁻³⁰⁰ to 10³⁰⁰, should preserve the mean length. |
| Adjacent fractional changes | Atlas Quant agreed exactly with pandas for 32 and 131,072 synthetic prices. | On a separate path of 1,200 halvings followed by 1,200 doublings, ordinary cumulative multiplication lost the recovery. Both Atlas Quant and a log-domain pandas calculation recovered the correct endpoint. |
| Training records | All five seven-session rolling series agreed with pandas across 8,214 synthetic rows. | A missing target time stays outside the denominator. A recorded zero stays inside it. |
| Listening calendar | All 5,481 before-and-after window pairs and 1,827 Friday review dates agreed with pandas. | Daily anchors run from 2024 through 2028. The checks include 490 short windows and 490 long windows caused by clock changes in Los Angeles. This says nothing about audience response. |
| Revenue imports | The pinned version of Channel Income OS treated two missing revenues and two zero revenues alike. pandas with a minimum of one observation distinguished them. | Three of four numeric comparisons agreed. The case with no observations is a documented discrepancy. A partial sum is only the sum of available figures, even when the two systems agree. |

### Follow-up on missing income

[The revised importer](https://github.com/Albertito-AI/channel-income-os/pull/16) now reports coverage separately. All 6,561 combinations in the [paired comparison](https://github.com/Albertito-AI/channel-income-os/blob/9ed35d2144f57f7bcdab4b207ebc9ca81042cfc9/benchmarks/revenue_coverage.py) agreed with the reference. All four original demo files stayed identical. The earlier measurement above remains available to reproduce the discrepancy.

## Timings from this run

All measurements are medians in microseconds. Each input stayed in memory. The pandas Series was prepared outside the timing loop. Each method received one warm-up. All six orders of the three methods were repeated four times to balance order. The timer covers one call and excludes output deletion.

| Task and size | Project | Library reference | Direct NumPy |
|---|---:|---:|---:|
| Circular mean length, 8 × 16 | 24.15 | 269.65 | 11.90 |
| Circular mean length, 1,024 × 128 | 8,032.60 | 9,450.76 | 5,704.07 |
| Fractional changes, 32 prices | 24.22 | 128.30 | 6.05 |
| Fractional changes, 131,072 prices | 219.73 | 367.78 | 97.33 |

For the smallest phase array, one minus [SciPy circular variance](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.circvar.html) took 11.17 times as long as the project call. The ratio fell to 1.18 on the larger array. The direct NumPy formulation was faster than either method at both sizes. The price reference used [pandas fractional changes](https://pandas.pydata.org/docs/reference/api/pandas.Series.pct_change.html) without filling. Direct NumPy uses differences divided by prior values. These shorter formulas assume valid inputs and omit project validation.

The timings come from one shared Linux environment. Load, hardware, input shape and library versions affect them. No result supports a tenfold advantage over the fastest implementation. For a performance decision, repeat on an idle target machine and retain every run, including regressions.

## Reproduce offline

Use Python 3.12.16 with NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3 and time zone data for Los Angeles and Singapore. Put the following four source directories and the listening protocol together in a parent directory called `checkouts`. Each link points to the tested revision. Obtain those revisions in separate directories to preserve existing work.

* [AlberTito-MasterMind](https://github.com/Albertito-AI/AlberTito-MasterMind/tree/919772cf036bfc3f24971f658b3348859117f46f)
* [atlas-quant](https://github.com/Albertito-AI/atlas-quant/tree/5ffb6e4656083c393011177d815bef0781e337f7)
* [evtalbert](https://github.com/Albertito-AI/evtalbert/tree/d2b78ad361e6227e1ba2d80b3711919f23361d65)
* [bert-chan-sustained-listening](https://github.com/Albertito-AI/bert-chan-sustained-listening/tree/b6d61b8d9ebad1b6ab9550bc4c06500b1930897f)
* [channel-income-os](https://github.com/Albertito-AI/channel-income-os/tree/153a5987ae8a59488b5b7de4185862f1c739e338)

Keep the original file bytes, including line endings. The `FILES` mapping lists the eight required source files and checks each SHA-256 digest before importing them in a fresh temporary package. Run these commands from the directory containing this note, adjusting the checkout path as needed.

```sh
python3 -B -m unittest discover -s . -p test_benchmark.py
python3 -I benchmark.py --sources /path/to/checkouts > repeat.json
```

The first command checks the register and recorded data using the standard library. The second executes the pinned programs. Numerical comparisons use absolute tolerance 10⁻¹². Time measurements have no pass threshold. The revenue exercise records both agreement and disagreement so readers can examine the exception. The other reference methods use [rolling windows](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html), [date ranges](https://pandas.pydata.org/docs/reference/api/pandas.date_range.html) and [sums with a minimum observation count](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.sum.html).
