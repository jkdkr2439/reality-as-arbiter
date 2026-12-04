# Research figure design and source

The current architecture review uses editable vector drawings for its system overview, Phase 19 mechanism and
quantitative comparison. Scientific relationships come from the audited implementation and aggregate evidence;
the figure style does not imply an additional model, training stage or demonstrated capability.

## Design references

The workflow follows [Academic Diagram](https://github.com/plbbl/academic-diagram-skill): inspect the current
implementation, select relevant visual references, draw editable objects, trace every arrow, and inspect the
rendered figures both separately and at paper size. Its Janus and CUT3R reference figures informed branch alignment,
grouping and feedback routing. No reference artwork is copied or redistributed here.

The overview separates three implemented pipelines rather than depicting a single integrated service. The Phase 19
figure distinguishes accepted receipts, repair candidates and backend UNKNOWN outcomes. Labels and captions preserve
the requirement to recheck composed proofs. Color is supplementary: labels, grouping and line styles also identify
the relationships. The comparison uses zero-based axes and retains the failed G85/G86 conclusions in the paper.

## Editable files and rebuild

- [Figure source](../paper/research_diagrams.py): native ReportLab shapes, text and connectors.
- [System overview](../paper/fig/review/system_map.svg), [Phase 19](../paper/fig/review/phase19_loop.svg), and
  [comparison](../paper/fig/review/comparison.svg): editable SVG exports. Matching PDF and PNG files are in the same folder.
- [Paper builder](../paper/build_review.py): embeds the drawings as vectors, rather than raster screenshots.

Install `requirements-publication.txt`, then run `python paper/build_review.py` from the repository root.
The current typography uses Cambria and Consolas from a Windows installation; the builder expects those fonts.
Rendered page previews and validation details are written to the ignored `tmp/` directory. They must be visually
reviewed again after a layout change; successful script execution alone is not visual approval.
