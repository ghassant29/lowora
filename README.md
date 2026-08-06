# Lowora Telegram Shop Bot

A Telegram shop bot with:

- English, Chinese, and Indonesian language selection
- Product list with categories, prices, and stock labels
- Wallet balance, top-up menu, and order history
- USDT BSC payment instructions
- Minimum top-up of 10 USD, with 10, 50, and 100 USD quick options
- Manual admin approval for submitted transaction hashes

## Setup

1. Create a bot with BotFather and copy the token.
2. Copy `.env.example` to `.env`.
3. Fill in:
   - `BOT_TOKEN`
   - `ADMIN_IDS`
   - `SUPPORT_USERNAME`
4. Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

5. Run the bot:

```bash
python3 bot.py
```

## Admin Commands

Approve a pending payment:

```text
/approve <payment_id>
```

Reject a pending payment:

```text
/reject <payment_id>
```

View pending payments:

```text
/pending
```

Add stock to a service:

```text
/stock <service_id> <quantity>
```

## Notes

Payments are manual-review by default. Users send a transaction hash after paying USDT on BSC to:

```text
0x09301ED50A02e97D79AbC2B43b3731357933b123
```

You can edit `services.json` to add, remove, rename, or reprice services.
