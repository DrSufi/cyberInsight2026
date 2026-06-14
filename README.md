# Cyber Threat Salience in Global Cybersecurity News Metadata

This repository contains the data, code, validation audit files, figure assets and manuscript snippets required to reproduce the analysis for:

**Cyber Threat Salience in Global Cybersecurity News Metadata**

Authors:
- Fahim Sufi, COEUS Institute, New Market, VA 22844, USA
- Musleh Alsulami, Department of Software Engineering, College of Computing, Umm Al-Qura University, Makkah 21961, Saudi Arabia

Corresponding author: research@fahimsufi.com

## Study overview

The study analyses cybersecurity news metadata as a measure of cyber threat salience. The analytical corpus contains 18,307 usable records collected between 3 October 2023 and 2 June 2026. Complete-month temporal analyses use 18,263 records from October 2023 to May 2026.

The analysis produces:

1. Dataset diagnostics and temporal reporting volume
2. Multi-label title-level cyber threat themes
3. Early-to-late theme salience transitions
4. Jensen-Shannon divergence from an early-period thematic baseline
5. Source concentration metrics, including top-domain shares, HHI, effective source diversity and Gini coefficient
6. A balanced audit of GPT-3.5 Turbo event code specificity against the rule-based thematic taxonomy

## Repository structure

```text
data/
  raw/
    cyber.xlsx
  validation/
    balanced_validation_sample_550.csv
    balanced_validation_summary.csv

code/
  01_prepare_and_analyse.py
  02_generate_figures.py
  03_balanced_gpt_audit.py

figures/
  figure_1_temporal_dynamics.png
  figure_2_thematic_distribution.png
  figure_3_temporal_shifts.png
  figure_4_source_concentration.png
  figure_5_3d_thematic_ridge.png
  figure_6_method_workflow.png

manuscript_snippets/
  introduction.tex
  discussion.tex
  method.tex
  table_3_balanced_validation.tex
  results_validation_subsection_balanced.tex
  cyber_References.bib

outputs/
  Generated files will be written here when the scripts are run.
```

## Reproducibility instructions

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the full analysis:

```bash
python code/01_prepare_and_analyse.py
python code/03_balanced_gpt_audit.py
python code/02_generate_figures.py
```

The scripts write processed CSV files, summary tables and figures to the `outputs/` directory.

## Notes on data

The dataset consists of cybersecurity news metadata, including titles, dates, source URLs, ratings and GPT-derived event codes. It does not contain full article bodies. Users should cite the original news sources where source URLs are available and should use the data for research, validation and reproducibility purposes.

## Citation

Please cite the associated manuscript if using this repository in academic work.
