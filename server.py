import os
import sys
import types
import threading
from flask import Flask

kalit = types.ModuleType("kalit")
kalit.BOT_TOKEN = os.environ["BOT_TOKEN"]
kalit.VT_KEY = os.environ["VT_KEY"]
sys.modules["kalit"] = kalit

from xafsizlik import main

app = Flask(__name__)

@app.get("/")
def health():
    return "Bot server ishlayapti", 200

if __name__ == "__main__":
    threading.Thread(target=main, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))
