# Report Analyst wireframes

Sketch screens of the Report Analyst UI (no CT Platform chrome). GitHub renders the PNGs below.

Syntax that these pages use (`{#id}`, `::: callout`, PDF overlays, selected config cards) lives in the [devolute/wiremd](https://github.com/devolute/wiremd) fork, branch [`feat/callouts`](https://github.com/devolute/wiremd/tree/feat/callouts).

```bash
npm install github:devolute/wiremd#feat/callouts
```

## Analysis

![Analysis](renders/analysis.png)

[Source](pages/analysis.md) · [HTML](out/analysis.html)

## View all results

![View all results](renders/view-all-results.png)

[Source](pages/view-all-results.md) · [HTML](out/view-all-results.html)

## PDF viewer

![PDF viewer](renders/report-viewer.png)

[Source](pages/report-viewer.md) · [HTML](out/report-viewer.html)

## Benchmarking

![Benchmarking](renders/benchmarking.png)

[Source](pages/benchmarking.md) · [HTML](out/benchmarking.html)

## Benchmark flow (proposal)

A proposed benchmark workflow across four screens: Upload & map → Evaluation → Results → Annotation.

### Upload and map

![Benchmark upload and map](renders/benchmark-upload-align-mapping.png)

[Source](pages/benchmark-upload-align-mapping.md) · [HTML](out/benchmark-upload-align-mapping.html)

### Evaluation

![Benchmark evaluation](renders/benchmark-evaluation.png)

[Source](pages/benchmark-evaluation.md) · [HTML](out/benchmark-evaluation.html)

### Results and comparison

![Benchmark results and comparison](renders/benchmark-results-compare.png)

[Source](pages/benchmark-results-compare.md) · [HTML](out/benchmark-results-compare.html)

### Annotation

![Benchmark annotation](renders/benchmark-annotation.png)

[Source](pages/benchmark-annotation.md) · [HTML](out/benchmark-annotation.html)

## Rebuild

Edit a page under `pages/`, then from a checkout of [devolute/wiremd@feat/callouts](https://github.com/devolute/wiremd/tree/feat/callouts):

```bash
npm run build
node bin/wiremd.js /path/to/report-analyst/docs/wireframes/pages/analysis.md \
  -s sketch -o /path/to/report-analyst/docs/wireframes/out/analysis.html
```

Repeat for `view-all-results`, `report-viewer`, `benchmarking`, and the four `benchmark-*` pages. Recapture PNGs into `renders/` if the figure should update on GitHub.
