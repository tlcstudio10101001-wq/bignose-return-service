name: 自動更新全台全家門市與 i郵箱站點

on:
  workflow_dispatch:
  schedule:
    - cron: '0 3 1 * *'

permissions:
  contents: write

jobs:
  fetch-and-commit:
    runs-on: ubuntu-latest
    steps:
      - name: 檢出倉庫程式碼
        uses: actions/checkout@v4

      - name: 設定 Python 3.11 環境
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: 執行全台全家門市與 i郵箱抓取腳本
        run: python fetch_stores.py

      - name: 自動提交並推送最新 JSON 至倉庫
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add familymart.json ibox.json 2>/dev/null || true
          if git diff --cached --quiet; then
            echo "站點資料無變動，無須提交。"
          else
            git commit -m "chore: 自動同步全台全家門市與 i郵箱最新站點資料"
            git push
          fi