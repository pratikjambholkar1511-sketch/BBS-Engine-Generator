
# BBS ENGINE — Free CAD-to-BBS MVP

A first working Streamlit prototype for preparing a Bar Bending Schedule from reinforcement information in CAD drawings.

## Run locally

1. Install Python 3.10 or newer.
2. Extract this ZIP.
3. Open a terminal in this folder and run:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser at the local address shown by Streamlit.

## Free online deployment

1. Create a GitHub account and a new public repository.
2. Upload `app.py`, `requirements.txt`, and `README.md`.
3. Open Streamlit Community Cloud: https://share.streamlit.io/
4. Sign in with GitHub, select the repository, choose `app.py`, and deploy.

Free hosting availability and limits are controlled by Streamlit and may change.

## Drawing format

This MVP accepts DXF. To convert a DWG in AutoCAD:
`OPEN DWG → SAVEAS → Files of type: AutoCAD DXF → Save`.

## What works now

- DXF upload and parsing of modelspace TEXT/MTEXT annotations.
- CAD layer/entity inspection.
- Basic detection suggestions for common diameter and spacing notes.
- Editable BBS table for all common RCC elements.
- Calculations for total bar length and steel weight.
- Excel and CSV export.

## Important limitations

This is not yet a fully automatic, fabrication-ready BBS extractor. A DXF may contain geometry, dimensions, annotations, blocks, xrefs, and multiple drawing layouts. This MVP does not reliably infer reinforcement bar shapes, bar counts, bends, hooks, laps, cover, anchorage, or distinguish every structural element automatically. The user must verify and enter the final bar mark, count, and cutting length.

Before using a schedule for procurement or fabrication, have a qualified engineer verify it against the latest approved structural drawings, project specifications, and applicable standards.

## Next development milestones

1. Recursive block and layout extraction.
2. Bar-shape recognition and shape-code library.
3. Dimension/leader association and bar-mark linking.
4. Spacing-based bar-count calculation with cover and distribution dimensions.
5. Project-specific bend deductions, hooks, laps, and anchorage rules.
6. Drawing preview with selectable entities and a review/approval workflow.
7. DWG conversion pipeline, subject to licensing and hosting constraints.
