#!/usr/bin/env sh
# Runs the tests, then the hardware-free simulation. No internet or extra packages needed.
set -e
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -t . -v
python3 -m roadlink.simulate --vehicles 200 --seed 7 --db data/demo.db --csv data/sample_events.csv
echo "Open the dashboard with:  pip install streamlit && streamlit run dashboard/app.py -- --db data/demo.db"
