import asyncio
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {
    int(item.strip())
    for item in os.getenv("ADMIN_IDS", "").split(",")
    if item.strip().isdigit()
}
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@LoworaSupport")
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/your_channel")
BSC_USDT_ADDRESS = os.getenv(
    "BSC_USDT_ADDRESS", "0x09301ED50A02e97D79AbC2B43b3731357933b123"
)
DATABASE_PATH = os.getenv("DATABASE_PATH", "lowora.sqlite3")
if not os.path.isabs(DATABASE_PATH):
    DATABASE_PATH = str(BASE_DIR / DATABASE_PATH)
MIN_TOPUP = 10
TOPUP_OPTIONS = [10, 50, 100]
SERVICES_PATH = BASE_DIR / "services.json"


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Lowora bot is running")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()


TEXT = {
    "en": {
        "language_saved": "Language saved: English",
        "choose_language": "Please choose the display language for the bot.",
        "welcome": "Welcome to Lowora",
        "support": "Support",
        "channel": "Channel",
        "quick": "Quick commands",
        "products": "Product list",
        "packages": "Packages",
        "wallet": "Wallet",
        "deposit": "Top up",
        "orders": "Order history",
        "language": "Language",
        "main_menu": "Main menu",
        "balance": "USD Balance",
        "recent": "Recent transactions",
        "no_orders": "No orders yet.",
        "select_product": "Choose a product below:",
        "stock": "Current stock",
        "from": "From",
        "duration": "Duration",
        "included": "Included",
        "bulk_pricing": "Bulk pricing",
        "buy": "Buy",
        "back": "Back to shop",
        "topup_title": "Top up your wallet",
        "topup_note": "Pay USDT on BSC/BEP20 only. Minimum top-up is $10.",
        "send_tx": "After payment, send your transaction hash in this chat.",
        "selected_amount": "Selected amount",
        "pending_tx": "Please send the BSC transaction hash for your payment.",
        "tx_received": "Payment submitted for review. Your balance will update after admin approval.",
        "insufficient": "Insufficient balance. Please top up your wallet first.",
        "ordered": "Order created successfully.",
        "out_stock": "This service is currently out of stock.",
        "admin_only": "Admin only.",
        "pending_empty": "No pending payments.",
        "approved": "Payment approved.",
        "rejected": "Payment rejected.",
    },
    "zh": {
        "language_saved": "语言已保存：中文",
        "choose_language": "请选择机器人的显示语言。",
        "welcome": "欢迎使用 Lowora",
        "support": "客服",
        "channel": "频道",
        "quick": "快捷命令",
        "products": "产品列表",
        "packages": "套餐",
        "wallet": "钱包",
        "deposit": "充值",
        "orders": "订单记录",
        "language": "语言",
        "main_menu": "主菜单",
        "balance": "美元余额",
        "recent": "最近交易",
        "no_orders": "暂无订单。",
        "select_product": "请选择下面的产品：",
        "stock": "当前库存",
        "from": "起价",
        "duration": "时长",
        "included": "包含",
        "bulk_pricing": "批量价格",
        "buy": "购买",
        "back": "返回商店",
        "topup_title": "充值钱包",
        "topup_note": "仅支持 BSC/BEP20 网络 USDT。最低充值 $10。",
        "send_tx": "付款后，请在此聊天中发送交易哈希。",
        "selected_amount": "选择金额",
        "pending_tx": "请发送您的 BSC 交易哈希。",
        "tx_received": "付款已提交审核。管理员批准后余额会更新。",
        "insufficient": "余额不足。请先充值钱包。",
        "ordered": "订单创建成功。",
        "out_stock": "该服务暂时缺货。",
        "admin_only": "仅管理员可用。",
        "pending_empty": "没有待审核付款。",
        "approved": "付款已批准。",
        "rejected": "付款已拒绝。",
    },
    "id": {
        "language_saved": "Bahasa disimpan: Indonesia",
        "choose_language": "Silakan pilih bahasa tampilan bot.",
        "welcome": "Selamat datang di Lowora",
        "support": "Dukungan",
        "channel": "Kanal",
        "quick": "Perintah cepat",
        "products": "Daftar produk",
        "packages": "Paket",
        "wallet": "Dompet",
        "deposit": "Top up",
        "orders": "Riwayat pesanan",
        "language": "Bahasa",
        "main_menu": "Menu utama",
        "balance": "Saldo USD",
        "recent": "Transaksi terbaru",
        "no_orders": "Belum ada pesanan.",
        "select_product": "Pilih produk di bawah:",
        "stock": "Stok saat ini",
        "from": "Mulai",
        "duration": "Durasi",
        "included": "Termasuk",
        "bulk_pricing": "Harga grosir",
        "buy": "Beli",
        "back": "Kembali ke toko",
        "topup_title": "Top up dompet",
        "topup_note": "Bayar USDT hanya di jaringan BSC/BEP20. Minimum top up $10.",
        "send_tx": "Setelah membayar, kirim hash transaksi di chat ini.",
        "selected_amount": "Jumlah dipilih",
        "pending_tx": "Silakan kirim hash transaksi BSC untuk pembayaran Anda.",
        "tx_received": "Pembayaran dikirim untuk ditinjau. Saldo diperbarui setelah admin menyetujui.",
        "insufficient": "Saldo tidak cukup. Silakan top up dompet terlebih dahulu.",
        "ordered": "Pesanan berhasil dibuat.",
        "out_stock": "Layanan ini sedang kosong.",
        "admin_only": "Khusus admin.",
        "pending_empty": "Tidak ada pembayaran tertunda.",
        "approved": "Pembayaran disetujui.",
        "rejected": "Pembayaran ditolak.",
    },
}


def db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                language TEXT NOT NULL DEFAULT 'en',
                balance REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                tx_hash TEXT,
                status TEXT NOT NULL DEFAULT 'waiting_tx',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                service_id TEXT NOT NULL,
                service_name TEXT NOT NULL,
                price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'created',
                created_at TEXT NOT NULL
            );
            """
        )


def services():
    return json.loads(SERVICES_PATH.read_text())


def save_services(items):
    SERVICES_PATH.write_text(json.dumps(items, indent=2) + "\n")


def get_user(user_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row:
            return row
        conn.execute(
            "INSERT INTO users (user_id, language, balance, created_at) VALUES (?, 'en', 0, ?)",
            (user_id, now()),
        )
        return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()


def lang(user_id):
    return get_user(user_id)["language"]


def t(user_id, key):
    return TEXT.get(lang(user_id), TEXT["en"]).get(key, TEXT["en"][key])


def main_keyboard(user_id):
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(f"🛍 {t(user_id, 'products')}", callback_data="products")],
            [InlineKeyboardButton(f"🎁 {t(user_id, 'packages')}", callback_data="packages")],
            [
                InlineKeyboardButton(f"💰 {t(user_id, 'wallet')}", callback_data="wallet"),
                InlineKeyboardButton(f"🏦 {t(user_id, 'deposit')}", callback_data="deposit"),
            ],
            [InlineKeyboardButton(f"📦 {t(user_id, 'orders')}", callback_data="orders")],
            [InlineKeyboardButton(f"💬 {t(user_id, 'support')}", url=f"https://t.me/{SUPPORT_USERNAME.lstrip('@')}")],
            [InlineKeyboardButton(f"🌐 {t(user_id, 'language')}", callback_data="languages")],
        ]
    )


def language_keyboard():
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🇬🇧 English", callback_data="set_lang:en"),
                InlineKeyboardButton("🇨🇳 中文", callback_data="set_lang:zh"),
                InlineKeyboardButton("🇮🇩 Indonesia", callback_data="set_lang:id"),
            ]
        ]
    )


def product_keyboard(user_id, packages=False):
    rows = []
    for item in services():
        is_package = item.get("category") == "Packages"
        if packages != is_package:
            continue
        price = service_price(item)
        rows.append(
            [
                InlineKeyboardButton(
                    f"{item['name']} | from ${price:.2f} ({item['stock']} left)",
                    callback_data=f"service:{item['id']}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(f"↩ {t(user_id, 'back')}", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def bulk_lines(user_id, item):
    tiers = item.get("bulk_pricing", [])
    if not tiers:
        return ""
    lines = ["", f"💎 <b>{t(user_id, 'bulk_pricing')}:</b>"]
    for tier in tiers:
        lines.append(f"- {tier['min_qty']}+: ${tier['price']:.2f}/item")
    return "\n".join(lines)


def service_price(item):
    variants = item.get("variants", [])
    if variants:
        return min(variant["price"] for variant in variants)
    return item.get("price", 0)


def variant_for(item, variant_id):
    variants = item.get("variants", [])
    if not variants:
        return {"id": "default", "label": "Default", "price": item.get("price", 0)}
    return next((variant for variant in variants if variant["id"] == variant_id), variants[0])


def specs_lines(user_id, item):
    specs = item.get("specs", [])
    if not specs:
        return ""
    lines = ["", f"📋 <b>{t(user_id, 'included')}:</b>"]
    lines.extend(f"• {spec}" for spec in specs)
    return "\n".join(lines)


def variant_keyboard(user_id, item):
    rows = []
    back_target = "packages" if item.get("category") == "Packages" else "products"
    back_label = t(user_id, "packages") if item.get("category") == "Packages" else t(user_id, "products")
    for variant in item.get("variants", []):
        rows.append(
            [
                InlineKeyboardButton(
                    f"🛒 {variant['label']} - ${variant['price']:.2f}",
                    callback_data=f"buy:{item['id']}:{variant['id']}",
                )
            ]
        )
    if not rows:
        rows.append(
            [
                InlineKeyboardButton(
                    f"🛒 {t(user_id, 'buy')} ${service_price(item):.2f}",
                    callback_data=f"buy:{item['id']}:default",
                )
            ]
        )
    rows.append([InlineKeyboardButton(f"↩ {back_label}", callback_data=back_target)])
    return InlineKeyboardMarkup(rows)


def topup_keyboard(user_id):
    rows = [
        [InlineKeyboardButton(f"${amount}", callback_data=f"topup:{amount}")]
        for amount in TOPUP_OPTIONS
    ]
    rows.append([InlineKeyboardButton(f"↩ {t(user_id, 'back')}", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    get_user(user_id)
    await update.message.reply_text(
        f"👋 <b>{t(user_id, 'welcome')}</b>\n\n{t(user_id, 'choose_language')}",
        parse_mode=ParseMode.HTML,
        reply_markup=language_keyboard(),
    )


async def languages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(t(user_id, "choose_language"), reply_markup=language_keyboard())


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = (
        f"👋 <b>{t(user_id, 'welcome')}</b>\n\n"
        f"💬 {t(user_id, 'support')}: {SUPPORT_USERNAME}\n"
        f"📣 {t(user_id, 'channel')}: {CHANNEL_URL}\n\n"
        f"<b>{t(user_id, 'quick')}:</b>\n"
        f"🛍 /products\n"
        f"🎁 /packages\n"
        f"💰 /wallet\n"
        f"🏦 /deposit\n"
        f"📦 /myorders\n"
        f"🌐 /languages"
    )
    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id)
        )
    else:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id))


async def show_products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    message = f"🧾 <b>{t(user_id, 'products')} - Lowora</b>\n\n{t(user_id, 'select_product')}"
    if update.callback_query:
        await update.callback_query.edit_message_text(
            message, parse_mode=ParseMode.HTML, reply_markup=product_keyboard(user_id)
        )
    else:
        await update.message.reply_text(message, parse_mode=ParseMode.HTML, reply_markup=product_keyboard(user_id))


async def show_packages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    message = f"🎁 <b>{t(user_id, 'packages')} - Lowora</b>\n\n{t(user_id, 'select_product')}"
    if update.callback_query:
        await update.callback_query.edit_message_text(
            message, parse_mode=ParseMode.HTML, reply_markup=product_keyboard(user_id, packages=True)
        )
    else:
        await update.message.reply_text(
            message, parse_mode=ParseMode.HTML, reply_markup=product_keyboard(user_id, packages=True)
        )


async def show_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    with db() as conn:
        txs = conn.execute(
            "SELECT amount, status, created_at FROM payments WHERE user_id = ? ORDER BY id DESC LIMIT 8",
            (user_id,),
        ).fetchall()
    lines = [f"💰 <b>{t(user_id, 'wallet').upper()}</b>", f"{t(user_id, 'balance')}: <b>${user['balance']:.2f}</b>"]
    if txs:
        lines += ["", f"<b>{t(user_id, 'recent')}</b>"]
        lines += [f"• {row['status']} [USD]: ${row['amount']:.2f}" for row in txs]
    else:
        lines += ["", f"/deposit {t(user_id, 'deposit').lower()}"]
    text = "\n".join(lines)
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id))
    else:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id))


async def show_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = (
        f"🏦 <b>{t(user_id, 'topup_title')}</b>\n\n"
        f"{t(user_id, 'topup_note')}\n\n"
        f"<b>BSC USDT address:</b>\n<code>{BSC_USDT_ADDRESS}</code>\n\n"
        f"{t(user_id, 'send_tx')}"
    )
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=topup_keyboard(user_id))
    else:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=topup_keyboard(user_id))


async def show_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    with db() as conn:
        rows = conn.execute(
            "SELECT id, service_name, price, status, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (user_id,),
        ).fetchall()
    if not rows:
        text = f"📦 <b>{t(user_id, 'orders')}</b>\n\n{t(user_id, 'no_orders')}"
    else:
        lines = [f"📦 <b>{t(user_id, 'orders')}</b>"]
        lines += [f"#{row['id']} • {row['service_name']} • ${row['price']:.2f} • {row['status']}" for row in rows]
        text = "\n".join(lines)
    if update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id))
    else:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=main_keyboard(user_id))


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    get_user(user_id)
    data = query.data

    if data == "menu":
        await menu(update, context)
    elif data == "languages":
        await query.edit_message_text(t(user_id, "choose_language"), reply_markup=language_keyboard())
    elif data.startswith("set_lang:"):
        selected = data.split(":", 1)[1]
        with db() as conn:
            conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (selected, user_id))
        await query.edit_message_text(t(user_id, "language_saved"), reply_markup=main_keyboard(user_id))
    elif data == "products":
        await show_products(update, context)
    elif data == "packages":
        await show_packages(update, context)
    elif data == "wallet":
        await show_wallet(update, context)
    elif data == "deposit":
        await show_deposit(update, context)
    elif data == "orders":
        await show_orders(update, context)
    elif data.startswith("topup:"):
        amount = float(data.split(":", 1)[1])
        with db() as conn:
            payment_id = conn.execute(
                "INSERT INTO payments (user_id, amount, status, created_at) VALUES (?, ?, 'waiting_tx', ?)",
                (user_id, amount, now()),
            ).lastrowid
        context.user_data["waiting_payment_id"] = payment_id
        await query.edit_message_text(
            f"🏦 <b>{t(user_id, 'selected_amount')}: ${amount:.2f}</b>\n\n"
            f"<code>{BSC_USDT_ADDRESS}</code>\n\n{t(user_id, 'pending_tx')}",
            parse_mode=ParseMode.HTML,
        )
    elif data.startswith("service:"):
        service_id = data.split(":", 1)[1]
        item = next((entry for entry in services() if entry["id"] == service_id), None)
        if not item:
            await query.edit_message_text("Service not found.", reply_markup=main_keyboard(user_id))
            return
        await query.edit_message_text(
            f"📦 <b>{item['name']}</b>\n\n"
            f"{item['description']}\n\n"
            f"📊 {t(user_id, 'stock')}: <b>{item['stock']}</b>\n"
            f"💵 {t(user_id, 'from')}: <b>${service_price(item):.2f}</b>"
            f"{specs_lines(user_id, item)}"
            f"{bulk_lines(user_id, item)}\n\n"
            f"⏳ <b>{t(user_id, 'duration')}:</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=variant_keyboard(user_id, item),
        )
    elif data.startswith("buy:"):
        parts = data.split(":")
        service_id = parts[1]
        variant_id = parts[2] if len(parts) > 2 else "default"
        await buy_service(query, user_id, service_id, variant_id)


async def buy_service(query, user_id, service_id, variant_id):
    items = services()
    item = next((entry for entry in items if entry["id"] == service_id), None)
    if not item:
        await query.edit_message_text("Service not found.", reply_markup=main_keyboard(user_id))
        return
    if item["stock"] <= 0:
        await query.edit_message_text(t(user_id, "out_stock"), reply_markup=main_keyboard(user_id))
        return
    variant = variant_for(item, variant_id)
    price = variant["price"]
    service_name = f"{item['name']} - {variant['label']}"
    with db() as conn:
        user = get_user(user_id)
        if user["balance"] < price:
            await query.edit_message_text(t(user_id, "insufficient"), reply_markup=main_keyboard(user_id))
            return
        conn.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (price, user_id))
        conn.execute(
            "INSERT INTO orders (user_id, service_id, service_name, price, status, created_at) VALUES (?, ?, ?, ?, 'created', ?)",
            (user_id, item["id"], service_name, price, now()),
        )
    item["stock"] -= 1
    save_services(items)
    await query.edit_message_text(f"✅ {t(user_id, 'ordered')}", reply_markup=main_keyboard(user_id))


async def receive_tx(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    payment_id = context.user_data.get("waiting_payment_id")
    if not payment_id:
        return
    tx_hash = update.message.text.strip()
    with db() as conn:
        payment = conn.execute(
            "SELECT * FROM payments WHERE id = ? AND user_id = ? AND status = 'waiting_tx'",
            (payment_id, user_id),
        ).fetchone()
        if not payment:
            context.user_data.pop("waiting_payment_id", None)
            return
        conn.execute(
            "UPDATE payments SET tx_hash = ?, status = 'pending' WHERE id = ?",
            (tx_hash, payment_id),
        )
    context.user_data.pop("waiting_payment_id", None)
    await update.message.reply_text(f"✅ {t(user_id, 'tx_received')}", reply_markup=main_keyboard(user_id))
    for admin_id in ADMIN_IDS:
        await context.bot.send_message(
            admin_id,
            f"New payment pending\n\nID: {payment_id}\nUser: {user_id}\nAmount: ${payment['amount']:.2f}\nTX: {tx_hash}\n\n/approve {payment_id}\n/reject {payment_id}",
        )


def is_admin(user_id):
    return user_id in ADMIN_IDS


async def pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text(t(user_id, "admin_only"))
        return
    with db() as conn:
        rows = conn.execute(
            "SELECT id, user_id, amount, tx_hash FROM payments WHERE status = 'pending' ORDER BY id ASC LIMIT 20"
        ).fetchall()
    if not rows:
        await update.message.reply_text(t(user_id, "pending_empty"))
        return
    await update.message.reply_text(
        "\n".join(
            f"#{row['id']} • user {row['user_id']} • ${row['amount']:.2f} • {row['tx_hash']}"
            for row in rows
        )
    )


async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text(t(user_id, "admin_only"))
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /approve <payment_id>")
        return
    payment_id = int(context.args[0])
    with db() as conn:
        payment = conn.execute("SELECT * FROM payments WHERE id = ? AND status = 'pending'", (payment_id,)).fetchone()
        if not payment:
            await update.message.reply_text("Payment not found or not pending.")
            return
        conn.execute("UPDATE payments SET status = 'approved' WHERE id = ?", (payment_id,))
        conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (payment["amount"], payment["user_id"]))
    await update.message.reply_text(f"✅ {t(user_id, 'approved')}")
    await context.bot.send_message(payment["user_id"], f"✅ {t(payment['user_id'], 'approved')} +${payment['amount']:.2f}")


async def reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text(t(user_id, "admin_only"))
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /reject <payment_id>")
        return
    payment_id = int(context.args[0])
    with db() as conn:
        payment = conn.execute("SELECT * FROM payments WHERE id = ? AND status = 'pending'", (payment_id,)).fetchone()
        if not payment:
            await update.message.reply_text("Payment not found or not pending.")
            return
        conn.execute("UPDATE payments SET status = 'rejected' WHERE id = ?", (payment_id,))
    await update.message.reply_text(f"❌ {t(user_id, 'rejected')}")
    await context.bot.send_message(payment["user_id"], f"❌ {t(payment['user_id'], 'rejected')}")


async def stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text(t(user_id, "admin_only"))
        return
    if len(context.args) != 2 or not context.args[1].isdigit():
        await update.message.reply_text("Usage: /stock <service_id> <quantity>")
        return
    service_id, quantity = context.args[0], int(context.args[1])
    items = services()
    for item in items:
        if item["id"] == service_id:
            item["stock"] = quantity
            save_services(items)
            await update.message.reply_text(f"Stock updated: {service_id} = {quantity}")
            return
    await update.message.reply_text("Service not found.")


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Copy .env.example to .env and add your Telegram bot token.")
    start_health_server()
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("products", show_products))
    app.add_handler(CommandHandler("packages", show_packages))
    app.add_handler(CommandHandler("wallet", show_wallet))
    app.add_handler(CommandHandler("deposit", show_deposit))
    app.add_handler(CommandHandler("myorders", show_orders))
    app.add_handler(CommandHandler("languages", languages))
    app.add_handler(CommandHandler("pending", pending))
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CommandHandler("reject", reject))
    app.add_handler(CommandHandler("stock", stock))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_tx))
    asyncio.set_event_loop(asyncio.new_event_loop())
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
