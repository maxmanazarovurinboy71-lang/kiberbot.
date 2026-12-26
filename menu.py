import json
import time
import traceback
import requests

import xafsizlik as bot  # eski kod o'zgarmaydi

SALOM = ("🛡 Salom! Men Kiber Qalqon botiman.\n"
         "Shubhali fayl yoki havolani yuboring, tekshirib beraman.\n"
         "⚠️ Shaxsiy hujjat yubormang.")

JAVOBLAR = {
    "havola": "🔗 Tekshiriladigan havolani yuboring.",
    "fayl": "📁 Faylni yuboring .",
    "qanday": ("Havola yoki fayl VirusTotal'dagi o'nlab antiviruslar bilan "
               "tekshiriladi.\n🔴 xavfli\n🟡 shubhali\n🟢 xavf topilmadi "
               ),
    "ochdim": ("🆘 Vahima qilmang:\n"
               "1. Sozlamalar → Qurilmalar: notanish seanslarni o'chiring.\n"
               "2. Ikki bosqichli tekshiruvni yoqing.\n"
               "3. Parol kiritgan bo'lsangiz, uni almashtiring.\n"
               "4. Karta ma'lumoti kiritgan bo'lsangiz, bankka qo'ng'iroq "
               "qilib kartani bloklating.\n"
               "5. Fayl o'rnatgan bo'lsangiz, o'chiring va antivirus bilan "
               "tekshiring."),
}

TUGMALAR = {"inline_keyboard": [
    [{"text": "🔗 Havola tekshirish", "callback_data": "havola"},
     {"text": "📁 Fayl tekshirish", "callback_data": "fayl"}],
    [{"text": "❓ Qanday ishlaydi", "callback_data": "qanday"},
     {"text": "🆘 Ochib qo'ydim", "callback_data": "ochdim"}],
]}


def menyu(chat):
    requests.post(f"{bot.TG}/sendMessage", timeout=30, data={
        "chat_id": chat, "text": SALOM,
        "reply_markup": json.dumps(TUGMALAR)})


def ishla(u):
    q = u.get("callback_query")
    if q:
        requests.post(f"{bot.TG}/answerCallbackQuery",
                      data={"callback_query_id": q["id"]}, timeout=30)
        bot.yubor(q["message"]["chat"]["id"], JAVOBLAR[q["data"]])
        return

    msg = u.get("message")
    if not msg:
        return
    chat = msg["chat"]["id"]
    url = bot.havola_top(msg)
    try:
        if "document" in msg:
            bot.tekshir(chat, msg["document"])
        elif url:
            bot.havola_tekshir(chat, url)
        else:
            menyu(chat)
    except Exception as e:
        kod = type(e).__name__
        print("Xato:", kod,
              [f.lineno for f in traceback.extract_tb(e.__traceback__)])
        bot.yubor(chat, f"Xatolik yuz berdi ({kod}).")


def main():
    offset = 0
    print("Menyuli bot ishga tushdi")
    while True:
        try:
            r = requests.get(f"{bot.TG}/getUpdates",
                             params={"offset": offset, "timeout": 30},
                             timeout=40).json()
            if not r.get("ok"):
                print("Telegram xatosi:", r.get("description"))
                time.sleep(5)
                continue
            for u in r["result"]:
                offset = u["update_id"] + 1
                ishla(u)
        except Exception as e:
            print("Xato:", type(e).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
