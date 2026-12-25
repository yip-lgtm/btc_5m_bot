#!/bin/bash
# BTC 5m Bot Auto-Runner (dry-run / signal-only)
# Runs one cycle every 81 seconds. Set TELEGRAM_TOKEN and
# TELEGRAM_CHAT_ID in your environment or .env first; never hardcode them.

cd "$(dirname "$0")"

while true; do
    echo "=== $(date -u) ===" >> btc_5m_runner.log
    python3 btc_5m_bot.py >> btc_5m_runner.log 2>&1
    echo "---" >> btc_5m_runner.log
    sleep 81
done
