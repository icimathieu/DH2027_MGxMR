# DH2027_MGxMR

```
.
├── pipeline/                  collection and OCR / layout inference
│   ├── plan.py                sampling plan (datasets, years, documents, pages)
│   ├── run.py                 collection entry point
│   ├── common.py              shared collection code
│   ├── datasets/              one module per dataset
│   ├── chandra_worker.py      Chandra (text and layout)
│   ├── pero_worker.py         PERO-OCR (printed)
│   ├── post_pero.py           shared loop for the workers below
│   ├── kraken_worker.py       Kraken (manuscript)
│   ├── htrflow_worker.py      HTRflow
│   ├── dfine_worker.py        D-FINE
│   ├── uploader.py            upload of images to Hugging Face
│   ├── pero_sync.py           upload of model outputs to Hugging Face
│   ├── etat_pages.py          one row per page with the state of each model
│   ├── check.sh
│   ├── setup_venvs.sh
│   └── orchestration/         job chaining scripts run on the servers
│       ├── chauffage/
│       └── rog/
├── xp/                        analyses
│   ├── lignes_*.py            line extraction from model outputs
│   ├── feat_*.py              page-level descriptors
│   ├── verite*.py             reference transcriptions
│   ├── accord*.py             agreement between models and with references
│   ├── tableau_accord.py      Table 2
│   ├── figures_papier.py      paper figures
│   ├── explo*.py              exploratory analyses
│   ├── variance.py, viz.py, planches.py, style.py
│   └── resultats/             tables produced by the scripts
│       ├── papier/
│       ├── ponctuation/
│       ├── mise_en_page/
│       └── transfert/
└── viz/                       figures produced by the scripts
    ├── papier/                paper figures (French)
    ├── papier_en/             paper figures (English)
    ├── ponctuation/
    ├── mise_en_page/
    ├── transfert/
    ├── premiere_passe/
    └── <family>/              one folder per family of documents
```
