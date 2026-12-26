import hashlib
import re
import time
import requests

from kalit import BOT_TOKEN, VT_KEY

TG = f"https://api.telegram.org/bot{BOT_TOKEN}"
VT = "https://www.virustotal.com/api/v3"

TURLAR = {
    "trojan": "Foydali dasturga o'xshab kirib, yashirin zarar yetkazishi mumkin",
    "stealer": "Parol, cookie va karta ma'lumotlarini o'g'irlashi mumkin",
    "ransomware": "Fayllarni qulflab, pul talab qilishi mumkin",
    "spyware": "Sizni yashirincha kuzatishi mumkin",
    "banker": "Bank ma'lumotlarini o'g'irlashi mumkin",
    "adware": "Keraksiz reklama chiqarishi mumkin",
    "miner": "Qurilma kuchidan kripto qazishda foydalanishi mumkin",
    "downloader": "Boshqa zararli fayllarni yuklab olishi mumkin",
    "dropper": "Ichidan boshqa zararli fayl chiqarishi mumkin",
    "worm": "O'zi boshqa qurilmalarga tarqalishi mumkin",
    "backdoor": "Begona odamga qurilmaga kirish yo'li ochishi mumkin",
}

RUXSATLAR = {
    "READ_SMS": "SMSlaringizni o'qiy oladi",
    "RECEIVE_SMS": "Kelgan SMSlarni (kodlarni ham) ushlay oladi",
    "SEND_SMS": "Sizning nomingizdan SMS yubora oladi",
    "READ_CONTACTS": "Kontaktlaringizni o'qiy oladi",
    "CAMERA": "Kameradan foydalana oladi",
    "RECORD_AUDIO": "Ovoz yoza oladi",
    "ACCESS_FINE_LOCATION": "Aniq joylashuvingizni bila oladi",
    "SYSTEM_ALERT_WINDOW": "Boshqa ilovalar ustiga oyna chiqara oladi",
    "REQUEST_INSTALL_PACKAGES": "Boshqa ilova o'rnatishni so'ray oladi",
}

oxirgi = 0


def vt(method, url, **kw):
    # Bepul kalit: daqiqasiga 4 ta so'rov
    global oxirgi
    time.sleep(max(0, 16 - (time.time() - oxirgi)))
    oxirgi = time.time()
    return requests.request(method, url, headers={"x-apikey": VT_KEY},
                            timeout=120, **kw)


def yubor(chat, matn):
    requests.post(f"{TG}/sendMessage",
                  data={"chat_id": chat, "text": matn[:4000]}, timeout=30)


def hisobot_ol(sha, data, nom):
    r = vt("GET", f"{VT}/files/{sha}")
    if r.status_code == 200:
        a = r.json()["data"]["attributes"]
        if a.get("last_analysis_results"):
            return a
    elif r.status_code != 404:
        r.raise_for_status()

    r = vt("POST", f"{VT}/files", files={"file": (nom, data)})
    r.raise_for_status()
    aid = r.json()["data"]["id"]

    for _ in range(20):
        r = vt("GET", f"{VT}/analyses/{aid}")
        r.raise_for_status()
        if r.json()["data"]["attributes"]["status"] == "completed":
            r = vt("GET", f"{VT}/files/{sha}")
            r.raise_for_status()
            return r.json()["data"]["attributes"]
    return None


def imkoniyatlar(sha, a):
    qator = []

    tasnif = a.get("popular_threat_classification", {})
    matn = str(tasnif).lower()
    for kalit, izoh in TURLAR.items():
        if kalit in matn:
            qator.append("• " + izoh)

    ruxsat = a.get("androguard", {}).get("permission_details", {})
    for toliq in ruxsat:
        qisqa = toliq.split(".")[-1]
        if qisqa in RUXSATLAR:
            qator.append("• Ruxsat so'raydi: " + RUXSATLAR[qisqa])

    r = vt("GET", f"{VT}/files/{sha}/behaviour_summary")
    if r.status_code == 200:
        b = r.json().get("data", {})
        bolimlar = [
            ("processes_created", "Jarayon ishga tushirgan"),
            ("files_written", "Fayl yozgan"),
            ("files_deleted", "Fayl o'chirgan"),
            ("registry_keys_set", "Windows sozlamalarini o'zgartirgan"),
            ("dns_lookups", "Internet manzillarini qidirgan"),
            ("ip_traffic", "Tarmoq orqali bog'langan"),
        ]
        for kalit, nomi in bolimlar:
            if b.get(kalit):
                qator.append(f"• Sinovda: {nomi} ({len(b[kalit])} ta)")

    if not qator:
        return "Fayl harakatlari haqida ma'lumot topilmadi."
    return "Nima qila oladi:\n" + "\n".join(qator)


def tekshir(chat, doc):
    if doc.get("file_size", 0) > 20 * 1024 * 1024:
        yubor(chat, "Fayl 20 MB dan katta.")
        return
    yubor(chat, "⏳ Tekshiryapman, bir necha daqiqa ketishi mumkin...")

    r = requests.get(f"{TG}/getFile",
                     params={"file_id": doc["file_id"]}, timeout=30).json()
    yol = r["result"]["file_path"]
    data = requests.get(
        f"https://api.telegram.org/file/bot{BOT_TOKEN}/{yol}",
        timeout=120).content
    sha = hashlib.sha256(data).hexdigest()

    a = hisobot_ol(sha, data, doc.get("file_name", "fayl"))
    if a is None:
        yubor(chat, "Tekshiruv hali tugamadi. Keyinroq qayta yuboring.")
        return

    s = a.get("last_analysis_stats", {})
    xavfli = s.get("malicious", 0)
    shubhali = s.get("suspicious", 0)
    jami = xavfli + shubhali + s.get("undetected", 0) + s.get("harmless", 0)

    if xavfli >= 5:
        baho = "🔴 XAVFLI. Ochmang!"
    elif xavfli or shubhali:
        baho = "🟡 SHUBHALI. Ehtiyot bo'ling."
    else:
        baho = "🟢 Xavf topilmadi (100% kafolat emas)."

    yubor(chat, f"{baho}\nXavfli: {xavfli}/{jami}, shubhali: {shubhali}\n\n"
                + imkoniyatlar(sha, a))


def havola_top(msg):
    matn = msg.get("text") or msg.get("caption") or ""
    belgilar = msg.get("entities") or msg.get("caption_entities") or []
    for b in belgilar:
        if b["type"] == "text_link":
            return b["url"]
    topildi = re.search(r"(https?://|www\.|t\.me/)\S+", matn)
    return topildi.group(0) if topildi else None


def havola_tekshir(chat, url):
    yubor(chat, "⏳ Havola tekshirilyapti...")
    r = vt("POST", f"{VT}/urls", data={"url": url})
    r.raise_for_status()
    aid = r.json()["data"]["id"]

    for _ in range(12):
        r = vt("GET", f"{VT}/analyses/{aid}")
        r.raise_for_status()
        javob = r.json()
        if javob["data"]["attributes"]["status"] == "completed":
            break
    else:
        yubor(chat, "Tekshiruv hali tugamadi. Keyinroq qayta yuboring.")
        return

    r = vt("GET", f"{VT}/urls/{javob['meta']['url_info']['id']}")
    r.raise_for_status()
    a = r.json()["data"]["attributes"]
    s = a.get("last_analysis_stats", {})
    xavfli = s.get("malicious", 0)
    shubhali = s.get("suspicious", 0)

    if xavfli >= 3:
        baho = "🔴 XAVFLI. Ochmang!"
    elif xavfli or shubhali:
        baho = "🟡 SHUBHALI. Ochmagan ma'qul."
    else:
        baho = "🟢 Xavf topilmadi (100% kafolat emas)."

    matn = f"{baho}\nXavfli: {xavfli}, shubhali: {shubhali}"
    oxiri = a.get("last_final_url")
    if oxiri and oxiri != url:
        matn += f"\nAslida olib boradi: {oxiri.replace('http', 'hxxp', 1)}"
    if xavfli or shubhali:
        belgilar = " ".join(
            str(x.get("result"))
            for x in a.get("last_analysis_results", {}).values()
            if x.get("category") in ("malicious", "suspicious"))
        belgilar += " " + " ".join(a.get("categories", {}).values())
        belgilar = belgilar.lower()

        xatarlar = []
        if "phishing" in belgilar:
            xatarlar.append("Soxta sahifa orqali login, parol, SMS kod yoki "
                            "karta ma'lumotini o'g'irlashi mumkin")
        if "malware" in belgilar:
            xatarlar.append("Zararli fayl yoki ilova yuklatishi mumkin")
        if "spam" in belgilar:
            xatarlar.append("Spam yoki aldov reklamalariga olib borishi mumkin")
        if not xatarlar:
            xatarlar.append("Antiviruslar aniq turini aytmagan")
        matn += "\n\nNima qilishi mumkin:\n" + "\n".join(
            "• " + x for x in xatarlar)
    matn += "\n\n⚠️ Bu havolada parol yoki Telegram kodini kiritmang."
    yubor(chat, matn)


def main():
    offset = 0
    print("Bot ishga tushdi")
    while True:
        try:
            r = requests.get(f"{TG}/getUpdates",
                             params={"offset": offset, "timeout": 30},
                             timeout=40).json()
            if not r.get("ok"):
                print("Telegram xatosi:", r.get("description"))
                time.sleep(5)
                continue
            for u in r["result"]:
                offset = u["update_id"] + 1
                msg = u.get("message")
                if not msg:
                    continue
                chat = msg["chat"]["id"]
                try:
                    url = havola_top(msg)
                    if "document" in msg:
                        tekshir(chat, msg["document"])
                    elif url:
                        havola_tekshir(chat, url)
                    else:
                        yubor(chat, "Tekshirish uchun fayl yoki havola yuboring.\n"
                                    "⚠️ Shaxsiy narsa yubormang: u "
                                    "VirusTotal'ga yuklanadi.")
                except Exception as e:
                    # Xato matnida token bo'lishi mumkin, faqat turi va kodi
                    kod = type(e).__name__
                    javob = getattr(e, "response", None)
                    if javob is not None:
                        kod += f" {javob.status_code}"
                    print("Xato:", kod)
                    yubor(chat, f"Xatolik yuz berdi ({kod}). "
                                "Keyinroq urinib ko'ring.")
        except Exception as e:
            print("Xato:", type(e).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
