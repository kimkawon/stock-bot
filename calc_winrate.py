name: Daily WinRate Update

on:
  schedule:
    - cron: '0 11 * * 1-5'
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: pip install pykrx pandas

      - name: Run winrate calculation
        run: python calc_winrate.py

      - name: Commit and push winrate_db.json
        run: |
          git config --global user.name "github-actions[bot]"
          git config --global user.email "github-actions[bot]@users.noreply.github.com"
          git add winrate_db.json
          git commit -m "Update winrate_db.json" || exit 0
          git push
