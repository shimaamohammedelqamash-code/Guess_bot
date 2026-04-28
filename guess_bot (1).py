import random
import os
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# ضع التوكن هنا
BOT_TOKEN = "ضع_التوكن_هنا"

# حفظ حالة كل لاعب
games = {}

MAX_ATTEMPTS = 20

def get_warmth(diff):
    pct = diff / 1_000_000
    if pct > 0.4:  return "🥶 بارد جداً"
    if pct > 0.2:  return "❄️ بارد"
    if pct > 0.1:  return "🌡️ دافي شوية"
    if pct > 0.05: return "🔥 دافي"
    if pct > 0.01: return "🔥🔥 سخن جداً"
    return "🌋 حارق! تقريباً!"

def get_bonus(secret, attempt):
    parity = "زوجي" if secret % 2 == 0 else "فردي"
    digit_sum = sum(int(d) for d in str(secret))
    nearest = round(secret / 100_000) * 100_000 or 100_000

    if attempt == 1:  return f"الرقم {parity}"
    if attempt == 3:  return f"مجموع أرقامه = {digit_sum}"
    if attempt == 5:  return f"قريب من الـ {nearest:,}"
    if attempt == 8:  return f"أول رقم فيه: {str(secret)[0]}"
    if attempt == 12: return f"أول رقمين: {str(secret)[:2]}"
    if attempt == 15: return f"أول ٣ أرقام: {str(secret)[:3]}"
    return ""

def new_game(user_id):
    games[user_id] = {
        "secret": random.randint(1, 1_000_000),
        "attempts": 0,
        "low": 1,
        "high": 1_000_000,
    }

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    new_game(user_id)
    await update.message.reply_text(
        "🎯 *لعبة تخمين الرقم!*\n\n"
        "اخترت رقم من *١* لـ *١,٠٠٠,٠٠٠*\n"
        "عندك *٢٠ محاولة* وهديك تلميحات تساعدك 💡\n\n"
        "ابعت رقمك الأول!",
        parse_mode="Markdown"
    )

async def handle_guess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()

    # لو مافيش لعبة شغالة
    if user_id not in games:
        await update.message.reply_text("ابعت /start عشان نبدأ لعبة جديدة! 🎮")
        return

    # تحقق إن الرسالة رقم
    if not text.isdigit():
        await update.message.reply_text("⚠️ ابعت رقم بس!")
        return

    val = int(text)
    game = games[user_id]

    if val < 1 or val > 1_000_000:
        await update.message.reply_text("⚠️ الرقم لازم يكون بين ١ و ١,٠٠٠,٠٠٠")
        return

    game["attempts"] += 1
    secret = game["secret"]
    attempt = game["attempts"]
    diff = abs(val - secret)

    # أصاب!
    if val == secret:
        del games[user_id]
        await update.message.reply_text(
            f"🎉 *أصبت!*\n\n"
            f"الرقم كان *{secret:,}*\n"
            f"وجبته في *{attempt}* محاولة!\n\n"
            f"ابعت /start للعبة جديدة 🔄",
            parse_mode="Markdown"
        )
        return

    # تحديث النطاق
    if val < secret:
        game["low"] = max(game["low"], val + 1)
    else:
        game["high"] = min(game["high"], val - 1)

    direction = "📈 الرقم أكبر" if val < secret else "📉 الرقم أصغر"
    warmth = get_warmth(diff)
    bonus = get_bonus(secret, attempt)
    remaining = MAX_ATTEMPTS - attempt

    msg = (
        f"المحاولة *{attempt}* من {MAX_ATTEMPTS}\n"
        f"رقمك: *{val:,}*\n\n"
        f"{direction}\n"
        f"{warmth}\n"
        f"النطاق: *{game['low']:,}* ← *{game['high']:,}*\n"
    )

    if bonus:
        msg += f"\n🔍 *تلميحة:* {bonus}\n"

    if remaining > 0:
        msg += f"\nباقي *{remaining}* محاولة"
    
    # خلصت المحاولات
    if attempt >= MAX_ATTEMPTS:
        del games[user_id]
        await update.message.reply_text(
            f"😅 *انتهت المحاولات!*\n\n"
            f"الرقم كان *{secret:,}*\n\n"
            f"ابعت /start للعبة جديدة 🔄",
            parse_mode="Markdown"
        )
        return

    await update.message.reply_text(msg, parse_mode="Markdown")

async def give_up(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in games:
        secret = games[user_id]["secret"]
        del games[user_id]
        await update.message.reply_text(
            f"🏳️ استسلمت!\nالرقم كان *{secret:,}*\n\nابعت /start للعبة جديدة!",
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text("مافيش لعبة شغالة. ابعت /start!")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("giveup", give_up))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_guess))
    print("✅ البوت شغال!")
    app.run_polling()

if __name__ == "__main__":
    main()
