# veynor-whale-alerts

Telegram alerts for large prediction market trades on Kalshi and Polymarket, powered by [Veynor](https://veynor.xyz).

```
🐋 $34,000 ✅ YES @ 33¢
Knicks vs Spurs · Game 5
🟢 Kalshi · Sports

[Trade on Veynor →](https://veynor.xyz/trade?...)
```

Polls every 2 minutes. Fires an alert for every new trade above your threshold (default $20,000). Links directly to the market on Veynor so you can act on it immediately.

## Setup

### 1. Create a Telegram bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Choose a name (e.g. "Whale Alerts") and a username (e.g. `my_whale_alerts_bot`)
4. BotFather gives you a token like `123456789:ABCdef...` — save it

### 2. Get your chat ID

**For a personal chat:**
1. Start a conversation with your new bot (search for it, click Start)
2. Send it any message
3. Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
4. Find `"chat":{"id": 123456789}` in the response — that number is your chat ID

**For a group or channel:**
1. Add your bot to the group/channel and make it an admin
2. Send a message in the group
3. Visit the same getUpdates URL — the chat ID will be negative (e.g. `-1001234567890`)

### 3. Get your Veynor API key

Sign up at [veynor.xyz](https://veynor.xyz) and copy your API key.

### 4. Configure and run

```bash
git clone https://github.com/sfrbuilds/veynor-whale-alerts-tg-bot
cd veynor-whale-alerts

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your keys
```

Run it:

```bash
VEYNOR_API_KEY=vey_sk_... \
TELEGRAM_BOT_TOKEN=123456789:ABCdef... \
TELEGRAM_CHAT_ID=-1001234567890 \
python3 bot.py
```

Or with a `.env` file:

```bash
export $(cat .env | xargs) && python3 bot.py
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `VEYNOR_API_KEY` | required | Your Veynor API key |
| `TELEGRAM_BOT_TOKEN` | required | From @BotFather |
| `TELEGRAM_CHAT_ID` | required | Personal, group, or channel ID |
| `MIN_NOTIONAL` | `20000` | Minimum trade size in USD |
| `POLL_INTERVAL_SECONDS` | `120` | How often to check (seconds) |
| `VENUE` | `all` | `all`, `kalshi`, or `polymarket` |

## Keep it running

**On a server (systemd):**

```bash
# /etc/systemd/system/whale-alerts.service
[Unit]
Description=Veynor Whale Alerts

[Service]
ExecStart=/usr/bin/python3 /path/to/bot.py
EnvironmentFile=/path/to/.env
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable whale-alerts
sudo systemctl start whale-alerts
```

**With screen (quick and simple):**

```bash
screen -S whales
export $(cat .env | xargs) && python3 bot.py
# Ctrl+A then D to detach
```

## Built on

- [Veynor](https://veynor.xyz): prediction market intelligence API (`pip install veynor`)
- Data: Kalshi and Polymarket, updated in real time
