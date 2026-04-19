#!/usr/bin/env python3
"""
Price Tracker Telegram Bot
Customer: Portfolio demo project

Features:
- /fiyat BTCUSDT → sends current price
- /top5 → top 5 gainers on Bitget
- /alarm BTCUSDT 100000 → sets price alert
- /alarmlar → lists your active alerts
- Hourly price broadcast for selected coin
"""
import os
import json
import time
import requests
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import asyncio

# ===== CONFIG (from .env) =====
from dotenv import load_dotenv
load_dotenv('/root/projects/price_tracker_bot/.env')

BOT_TOKEN = os.getenv('BOT_TOKEN')
MY_CHAT_ID = int(os.getenv('MY_CHAT_ID', '0'))
HOURLY_COIN = os.getenv('HOURLY_COIN', 'BTCUSDT')

ALARM_FILE = '/root/projects/price_tracker_bot/alarms.json'

# ===== BITGET API =====

def get_price(symbol):
    """Get current spot price from Bitget."""
    try:
        url = f"https://api.bitget.com/api/v2/spot/market/tickers?symbol={symbol}"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get('code') == '00000' and data.get('data'):
            return float(data['data'][0]['lastPr'])
        return None
    except Exception as e:
        print(f"Price error: {e}")
        return None

def get_top_gainers(n=5):
    """Get top N gainers on Bitget spot."""
    try:
        url = "https://api.bitget.com/api/v2/spot/market/tickers"
        r = requests.get(url, timeout=10)
        data = r.json()
        if data.get('code') != '00000':
            return []
        coins = []
        for c in data['data']:
            try:
                change = float(c.get('change24h', 0)) * 100
                coins.append({
                    'symbol': c['symbol'],
                    'price': float(c['lastPr']),
                    'change_pct': change
                })
            except: continue
        coins.sort(key=lambda x: x['change_pct'], reverse=True)
        return coins[:n]
    except Exception as e:
        print(f"Top gainers error: {e}")
        return []

# ===== ALARM STORAGE =====

def load_alarms():
    if not os.path.exists(ALARM_FILE):
        return []
    try:
        with open(ALARM_FILE) as f:
            return json.load(f)
    except:
        return []

def save_alarms(alarms):
    with open(ALARM_FILE, 'w') as f:
        json.dump(alarms, f, indent=2)

# ===== TELEGRAM COMMANDS =====

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = (
        "👋 Price Tracker Bot\n\n"
        "Available commands:\n"
        "/fiyat <SYMBOL> - current price (e.g. /fiyat BTCUSDT)\n"
        "/top5 - top 5 gainers on Bitget\n"
        "/alarm <SYMBOL> <PRICE> - set price alert\n"
        "/alarmlar - list active alerts\n"
        "/sil <SYMBOL> - delete alarm\n"
    )
    await update.message.reply_text(msg)

async def cmd_fiyat(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Usage: /fiyat BTCUSDT")
        return
    symbol = ctx.args[0].upper()
    price = get_price(symbol)
    if price is None:
        await update.message.reply_text(f"❌ {symbol} not found or error.")
    else:
        await update.message.reply_text(f"💰 {symbol}: ${price:,.4f}")

async def cmd_top5(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    coins = get_top_gainers(5)
    if not coins:
        await update.message.reply_text("❌ Could not fetch top gainers.")
        return
    lines = ["🚀 Top 5 Gainers (24h):"]
    for i, c in enumerate(coins, 1):
        lines.append(f"{i}. {c['symbol']}: ${c['price']:,.4f} ({c['change_pct']:+.2f}%)")
    await update.message.reply_text("\n".join(lines))

async def cmd_alarm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text("Usage: /alarm BTCUSDT 100000")
        return
    symbol = ctx.args[0].upper()
    try:
        target = float(ctx.args[1])
    except:
        await update.message.reply_text("❌ Price must be a number.")
        return
    
    current = get_price(symbol)
    if current is None:
        await update.message.reply_text(f"❌ {symbol} not found.")
        return
    
    direction = 'up' if target > current else 'down'
    alarms = load_alarms()
    alarms.append({
        'symbol': symbol,
        'target': target,
        'direction': direction,
        'chat_id': update.effective_chat.id,
        'created': datetime.now().isoformat()
    })
    save_alarms(alarms)
    await update.message.reply_text(
        f"🔔 Alarm set: {symbol} {direction} to ${target:,.2f}\n"
        f"Current: ${current:,.4f}"
    )

async def cmd_alarmlar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    alarms = load_alarms()
    my_alarms = [a for a in alarms if a['chat_id'] == update.effective_chat.id]
    if not my_alarms:
        await update.message.reply_text("No active alarms.")
        return
    lines = ["🔔 Your alarms:"]
    for a in my_alarms:
        lines.append(f"  {a['symbol']}: {a['direction']} ${a['target']:,.2f}")
    await update.message.reply_text("\n".join(lines))

async def cmd_sil(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Usage: /sil BTCUSDT")
        return
    symbol = ctx.args[0].upper()
    alarms = load_alarms()
    before = len(alarms)
    alarms = [a for a in alarms 
              if not (a['symbol'] == symbol and a['chat_id'] == update.effective_chat.id)]
    removed = before - len(alarms)
    save_alarms(alarms)
    if removed > 0:
        await update.message.reply_text(f"🗑️ Deleted {removed} alarm(s) for {symbol}")
    else:
        await update.message.reply_text(f"No alarms found for {symbol}")

# ===== BACKGROUND TASKS =====

async def alarm_checker(app):
    """Check alarms every 30 seconds."""
    while True:
        try:
            alarms = load_alarms()
            if not alarms:
                await asyncio.sleep(30)
                continue
            
            triggered = []
            for a in alarms:
                price = get_price(a['symbol'])
                if price is None: continue
                
                hit = False
                if a['direction'] == 'up' and price >= a['target']:
                    hit = True
                elif a['direction'] == 'down' and price <= a['target']:
                    hit = True
                
                if hit:
                    msg = (
                        f"🚨 ALARM TRIGGERED!\n\n"
                        f"{a['symbol']} reached ${price:,.4f}\n"
                        f"Your target: ${a['target']:,.2f} ({a['direction']})"
                    )
                    try:
                        await app.bot.send_message(chat_id=a['chat_id'], text=msg)
                        triggered.append(a)
                    except Exception as e:
                        print(f"Send error: {e}")
            
            # Remove triggered alarms
            if triggered:
                remaining = [a for a in alarms if a not in triggered]
                save_alarms(remaining)
        except Exception as e:
            print(f"Alarm checker error: {e}")
        
        await asyncio.sleep(30)

async def hourly_broadcast(app):
    """Send hourly price to MY_CHAT_ID."""
    # Wait until next top of hour
    while True:
        try:
            if MY_CHAT_ID == 0:
                await asyncio.sleep(3600)
                continue
            
            now = datetime.now()
            wait_sec = (60 - now.minute) * 60 - now.second
            if wait_sec < 1: wait_sec = 3600
            await asyncio.sleep(wait_sec)
            
            price = get_price(HOURLY_COIN)
            if price is not None:
                msg = f"⏰ Hourly update\n{HOURLY_COIN}: ${price:,.4f}\n{datetime.now().strftime('%H:%M')}"
                await app.bot.send_message(chat_id=MY_CHAT_ID, text=msg)
        except Exception as e:
            print(f"Hourly broadcast error: {e}")
            await asyncio.sleep(60)

# ===== MAIN =====

async def on_startup(app):
    print("[Bot] Starting background tasks...")
    asyncio.create_task(alarm_checker(app))
    asyncio.create_task(hourly_broadcast(app))

def main():
    if not BOT_TOKEN:
        print("ERROR: BOT_TOKEN not set in .env")
        return
    
    print(f"[Bot] Starting price tracker bot...")
    print(f"[Bot] Hourly broadcast coin: {HOURLY_COIN}")
    
    app = Application.builder().token(BOT_TOKEN).post_init(on_startup).build()
    
    app.add_handler(CommandHandler('start', cmd_start))
    app.add_handler(CommandHandler('fiyat', cmd_fiyat))
    app.add_handler(CommandHandler('top5', cmd_top5))
    app.add_handler(CommandHandler('alarm', cmd_alarm))
    app.add_handler(CommandHandler('alarmlar', cmd_alarmlar))
    app.add_handler(CommandHandler('sil', cmd_sil))
    
    print("[Bot] Ready. Press Ctrl+C to stop.")
    app.run_polling()

if __name__ == '__main__':
    main()
