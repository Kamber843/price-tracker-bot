# Crypto Price Tracker — Telegram Bot

A lightweight Telegram bot for real-time cryptocurrency price tracking, top gainer monitoring, and customizable price alerts. Built for Bitget exchange, deployable on any Linux VPS.

## Features

- 💰 **Real-time prices** — Query any Bitget spot symbol via `/fiyat BTCUSDT`
- 🚀 **Top gainers** — Track the 5 biggest 24h gainers with `/top5`
- 🔔 **Smart alerts** — Set price targets (up or down) with `/alarm SYMBOL PRICE`
- ⏰ **Hourly updates** — Automatic broadcast of your favorite coin every hour
- 📋 **Alert management** — List (`/alarmlar`) and delete (`/sil`) alarms
- 🔄 **Auto-restart** — Runs as a systemd service, survives crashes and reboots
- 📊 **No external database** — JSON-based alert persistence, zero setup overhead

## Tech Stack

- **Python 3.12+**
- **python-telegram-bot** (async)
- **Bitget public API** (no auth needed for prices)
- **systemd** (Linux service management)

## Quick Start

### 1. Clone and install

    git clone https://github.com/Kamber843/price-tracker-bot.git
    cd price-tracker-bot
    pip install -r requirements.txt

### 2. Configure

Create a Telegram bot via [@BotFather](https://t.me/BotFather) and get your chat ID from [@userinfobot](https://t.me/userinfobot).

    cp .env.example .env
    nano .env

### 3. Run

    python3 price_tracker.py

### 4. Deploy as systemd service (recommended)

    sudo cp price_tracker.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable price_tracker
    sudo systemctl start price_tracker
    sudo systemctl status price_tracker

## Commands

| Command | Description | Example |
|---------|-------------|---------|
| `/start` | Show help menu | `/start` |
| `/fiyat <SYMBOL>` | Get current price | `/fiyat BTCUSDT` |
| `/top5` | Top 5 gainers (24h) | `/top5` |
| `/alarm <SYMBOL> <PRICE>` | Set price alert | `/alarm ETHUSDT 3000` |
| `/alarmlar` | List your alerts | `/alarmlar` |
| `/sil <SYMBOL>` | Delete alert | `/sil ETHUSDT` |

## Project Structure

    price-tracker-bot/
    ├── price_tracker.py        # Main bot logic
    ├── requirements.txt        # Python dependencies
    ├── .env.example            # Configuration template
    ├── .gitignore              # Git exclusions
    ├── price_tracker.service   # systemd unit file
    └── README.md               # This file

## Configuration

All settings via environment variables in `.env`:

- `BOT_TOKEN` — Telegram bot token from BotFather
- `MY_CHAT_ID` — Your Telegram user ID (for hourly broadcasts)
- `HOURLY_COIN` — Symbol for hourly price updates (default: `BTCUSDT`)

## Deployment Notes

- Tested on Ubuntu 24.04 LTS
- Low resource usage: ~40MB RAM, negligible CPU
- Background alarm checker polls every 30 seconds
- Hourly broadcast aligns to the top of each hour

## Custom Development

This bot is a template. Common extensions include:
- Multi-exchange support (Binance, Bybit, Coinbase)
- Technical indicator alerts (RSI, MACD crossovers)
- Portfolio tracking with P&L
- Multi-user authentication
- Web dashboard

Available for custom trading bot and Telegram integration work.

## License

MIT License — use freely for personal or commercial projects.

## Author

Built by **Kamber Fahri Shaban** — Python developer specializing in crypto bots, API integration, and Linux deployment. Based in The Netherlands.

- GitHub: [@Kamber843](https://github.com/Kamber843)
- Available for Bitget/Binance/Bybit bot development, VPS deployment, and Telegram automation projects.
