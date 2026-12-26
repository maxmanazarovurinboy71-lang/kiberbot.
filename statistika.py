import json
import os

import kalit
import menu  # eski kodlar o'zgarmaydi

FAYL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "foydalanuvchilar.json")

try:
    with open(FAYL) as f:
        odamlar = set(json.load(f))
except FileNotFoundError:
    odamlar = set()

ADMIN_ID = getattr(kalit, "ADMIN_ID", 0)
ISMLAR = os.path.join(os.path.dirname(FAYL), "ismlar.json")

try:
    with open(ISMLAR, encoding="utf-8") as f:
        ismlar = json.load(f)
except FileNotFoundError:
    ismlar = {}

asl_ishla = menu.ishla
ASL_SALOM = menu.SALOM


def ishla(u):
    q = u.get("callback_query")
    msg = u.get("message") or (q or {}).get("message")
    if msg:
        chat = msg["chat"]["id"]
        if chat not in odamlar:
            odamlar.add(chat)
            with open(FAYL, "w") as f:
                json.dump(list(odamlar), f)
        kim = (q or u.get("message"))["from"]
        ism = kim.get("first_name", "Ismsiz")
        if kim.get("username"):
            ism += " @" + kim["username"]
        if ismlar.get(str(chat)) != ism:
            ismlar[str(chat)] = ism
            with open(ISMLAR, "w", encoding="utf-8") as f:
                json.dump(ismlar, f, ensure_ascii=False)
        matn = u.get("message", {}).get("text")
        if matn == "/id":
            menu.bot.yubor(chat, f"Sizning ID: {chat}")
            return
        if matn == "/kimlar":
            if chat != ADMIN_ID:
                menu.bot.yubor(chat, "Bu buyruq faqat admin uchun.")
                return
            royxat = "\n".join(f"{n}. {i}" for n, i
                               in enumerate(ismlar.values(), 1))
            for b in range(0, len(royxat), 4000):
                menu.bot.yubor(chat, royxat[b:b + 4000])
            return
        if u.get("message", {}).get("text") == "/stat":
            menu.bot.yubor(chat, f"👥 Botdan {len(odamlar)} kishi foydalangan.")
            return
    menu.SALOM = f"{ASL_SALOM}\n\n👥 Foydalanuvchilar: {len(odamlar)}"
    asl_ishla(u)


menu.ishla = ishla

if __name__ == "__main__":
    menu.main()
