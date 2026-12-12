"""Tuzatishlar sinovi — tarmoqsiz, kamerasiz ishlaydi.

    python tests/test_tuzatishlar.py            # tez sinovlar
    python tests/test_tuzatishlar.py --video    # + sinov videosida to'liq yurgizish
                                                #   (avval: python tools/make_test_video.py)
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse

ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ILDIZ)
os.chdir(ILDIZ)
for _oqim in (sys.stdout, sys.stderr):      # Windows konsolida harflar buzilmasin
    try:
        _oqim.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

OTDI, YIQILDI = [], []


def tekshir(nom, shart, izoh=""):
    (OTDI if shart else YIQILDI).append(nom)
    print(f"  [{'ok' if shart else 'XATO'}] {nom}" + (f" — {izoh}" if izoh and not shart else ""))


def init_data(token, user_id, buz=False):
    """Telegram WebApp initData — berilgan token bilan imzolangan."""
    juft = {"auth_date": "1", "user": json.dumps({"id": user_id})}
    qator = "\n".join(f"{k}={juft[k]}" for k in sorted(juft))
    sir = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    h = hmac.new(sir, qator.encode(), hashlib.sha256).hexdigest()
    if buz:
        h = "0" * len(h)
    return urllib.parse.urlencode({**juft, "hash": h})


# ---------------------------------------------------------------- 1. lokal server
print("1. Lokal Mini App serveri — ruxsat tekshiruvi")
from webapp import server as ws  # noqa: E402

ws.CTX.update(token="", owner="", dev=False)
tekshir("bo'sh token: soxta imzo RAD etiladi", ws._check(init_data("", "")) is False)
tekshir("bo'sh token: bo'sh so'rov rad etiladi", ws._check("") is False)
ws.CTX.update(token="111:AAA", owner="", dev=False)
tekshir("egasi yo'q: rad etiladi", ws._check(init_data("111:AAA", "")) is False)
ws.CTX.update(token="111:AAA", owner="42", dev=False)
tekshir("to'g'ri imzo + egasi: qabul qilinadi", ws._check(init_data("111:AAA", 42)) is True)
tekshir("begona foydalanuvchi: rad etiladi", ws._check(init_data("111:AAA", 43)) is False)
tekshir("buzilgan imzo: rad etiladi", ws._check(init_data("111:AAA", 42, buz=True)) is False)
tekshir("boshqa token bilan imzo: rad etiladi", ws._check(init_data("222:BBB", 42)) is False)

# ---------------------------------------------------------------- 2. koordinata
print("2. Chiziq/zona koordinatasi (nisbiy va piksel)")
import main as asosiy  # noqa: E402

nis = {"line": [[0.5, 0.0], [0.5, 1.0]],
       "zone": [[0.25, 0.5], [0.75, 0.5], [0.75, 1.0], [0.25, 1.0]]}
p1 = asosiy.koord_piksel(nis, 704, 576)
p2 = asosiy.koord_piksel(nis, 1920, 1080)
tekshir("nisbiy -> 704x576", p1["line"] == [[352, 0], [352, 576]], str(p1))
tekshir("nisbiy -> 1920x1080", p2["line"] == [[960, 0], [960, 1080]], str(p2))
tekshir("zona ham o'tkaziladi", p2["zone"][1] == [1440, 540], str(p2))
eski = {"line": [[85, 255], [515, 218]], "zone": [[180, 250], [470, 235], [600, 480]]}
tekshir("piksel sozlama o'zgarmaydi", asosiy.koord_piksel(eski, 1920, 1080) == eski)
tekshir("chiziqsiz kamera", asosiy.koord_piksel({"channel": 3}, 704, 576) == {})

# ---------------------------------------------------------------- 3. alert profillari
print("3. Alert profillari")
import qurilma  # noqa: E402

soz = [{"kanal": 1, "nom": "kirish", "vazifa": "kirish"},
       {"kanal": 2, "nom": "kassa", "vazifa": "kassa"},
       {"kanal": 3, "nom": "zal", "vazifa": None},
       {"kanal": 4, "nom": "ombor", "vazifa": ""},
       {"kanal": 5, "nom": "kocha", "vazifa": "kocha"},
       {"kanal": 6, "nom": "yolak", "vazifa": "tahlilsiz"}]


def nomlar(q):
    return sorted(r["name"] for r in q)


eski_q = qurilma.qoidalar_yasa(soz[:4])
tekshir("profilsiz = avvalgi to'plam",
        nomlar(eski_q) == sorted(["navbat_uzun", "kassada_odam", "kirishda_odam",
                                  "kassada_notanish", "tunda_kirish", "tunda_kassa",
                                  "tunda_zal", "tunda_ombor", "harakat_zal",
                                  "harakat_ombor"]), str(nomlar(eski_q)))
tun = next(r for r in eski_q if r["name"] == "tunda_zal")
kun = next(r for r in eski_q if r["name"] == "harakat_zal")
tekshir("profilsiz: tun 22-07, kun 07-22",
        (tun["soat_dan"], tun["soat_gacha"], kun["soat_dan"], kun["soat_gacha"])
        == (22, 7, 7, 22))

dq = qurilma.qoidalar_yasa(soz, profil={"nom": "dokon", "ish_dan": 9, "ish_gacha": 20})
tekshir("dokon: faqat navbat + ishdan tashqari harakat",
        nomlar(dq) == sorted(["navbat_uzun", "tunda_kirish", "tunda_kassa",
                              "tunda_zal", "tunda_ombor"]), str(nomlar(dq)))
t = next(r for r in dq if r["name"] == "tunda_zal")
tekshir("dokon: ish soati profildan (20 -> 09)", (t["soat_dan"], t["soat_gacha"]) == (20, 9))
tekshir("dokon: ko'cha kamerasida tungi alert yo'q",
        not any(r["kamera"] == "kocha" for r in dq))
tekshir("tahlilsiz kameraga qoida yo'q",
        not any(r["kamera"] == "yolak" for r in dq + qurilma.qoidalar_yasa(soz)))
tekshir("ombor: ko'cha kamerasida harakat alerti yo'q",
        not any(r["kamera"] == "kocha" for r in qurilma.qoidalar_yasa(soz)))
tekshir("jim: qoida yo'q", qurilma.qoidalar_yasa(soz, profil={"nom": "jim"}) == [])
aniq = [{"name": "x", "kamera": "zal", "metrika": "kadrda"}]
tekshir("bulut bergan qoidalar o'zgarmaydi",
        qurilma.qoidalar_yasa(soz, qoidalar=aniq, profil={"nom": "jim"}) is aniq)

from events.engine import RuleEngine  # noqa: E402

eng = RuleEngine([dict(t, davomiylik=0, cooldown=0)])


def soat(kun, s):
    return dt.datetime(2026, 11, kun, s, 30).timestamp()


tekshir("dokon tungi qoida 22:30 da ishlaydi",
        len(eng.update("zal", {"kadrda": 1}, soat(10, 22))) == 1)
tekshir("dokon tungi qoida 03:30 da ishlaydi (yarim tundan keyin)",
        len(eng.update("zal", {"kadrda": 1}, soat(11, 3))) == 1)
tekshir("dokon tungi qoida 12:30 da JIM",
        eng.update("zal", {"kadrda": 5}, soat(11, 12)) == [])

# ---------------------------------------------------------------- 4. config yozish
print("4. config.yaml yozish")
import yaml  # noqa: E402

with tempfile.TemporaryDirectory() as vaqt:
    os.chdir(vaqt)
    try:
        qurilma.BULUT = "https://sinov.example"
        qurilma.holat_yoz({"nvr": {"ip": "10.0.0.5", "user": "admin", "pass": "p"},
                           "token": "tok"})
        soz2 = [dict(k) for k in soz]
        soz2[0]["line"] = [[0.1, 0.4], [0.7, 0.4]]
        ozgardi = qurilma.config_yoz(soz2, None, {"nom": "dokon"})
        conf = yaml.safe_load(open("config.yaml", encoding="utf-8"))
        tekshir("config yozildi", ozgardi is True)
        tekshir("tahlilsiz kamera tahlilga qo'shilmadi",
                sorted(conf["cameras"]) == ["kassa", "kirish", "kocha", "ombor", "zal"],
                str(sorted(conf["cameras"])))
        tekshir("nisbiy chiziq o'zgarishsiz o'tdi",
                conf["cameras"]["kirish"]["line"] == [[0.1, 0.4], [0.7, 0.4]])
        tekshir("bulut manzili sozlamaga yozildi", conf["railway_url"] == "https://sinov.example")
        tekshir("lokal bot tokeni bo'sh (bulut rejimi)", conf["telegram"]["token"] == "")
        tekshir("qoidalar profil bo'yicha", nomlar(conf["rules"]) == nomlar(dq))
        tekshir("standart: xaridor rasmi va kassa kadri yozilmaydi, hodim davomati qoladi",
                (conf["odam_indeks"], conf["hodim_yuz"], conf["kadr_arxiv"])
                == (False, True, False), str(conf))
        qurilma.config_yoz(soz2, None, {"nom": "dokon", "odam_indeks": True,
                                        "hodim_yuz": True, "kadr_arxiv": True})
        conf_i = yaml.safe_load(open("config.yaml", encoding="utf-8"))
        tekshir("profil so'rasa indeks/arxiv yoqiladi",
                (conf_i["odam_indeks"], conf_i["hodim_yuz"], conf_i["kadr_arxiv"])
                == (True, True, True), str(conf_i))
        qurilma.config_yoz(soz2, None, {"nom": "dokon", "hodim_yuz": False})
        conf_h = yaml.safe_load(open("config.yaml", encoding="utf-8"))
        tekshir("profil so'rasa davomat ham o'chadi",
                (conf_h["odam_indeks"], conf_h["hodim_yuz"]) == (False, False))
        qurilma.config_yoz(soz2, None, {"nom": "dokon"})
        tekshir("o'zgarmasa qayta yozilmaydi",
                qurilma.config_yoz(soz2, None, {"nom": "dokon"}) is False)
        tekshir("profil o'zgarsa qayta yoziladi",
                qurilma.config_yoz(soz2, None, {"nom": "jim"}) is True)
    finally:
        os.chdir(ILDIZ)

# ---------------------------------------------------------------- 4b. faqat sanoq
print("4b. Faqat sanoq: sonlar bazaga, rasm diskka emas")
import sqlite3  # noqa: E402

from storage.db import Database  # noqa: E402
from storage.person_index import qoldiq_tozala  # noqa: E402

with tempfile.TemporaryDirectory() as vaqt:
    eski_db = os.path.join(vaqt, "eski.db")
    c = sqlite3.connect(eski_db)            # kadrda_max ustunisiz eski baza
    c.execute("CREATE TABLE metrics (ts INTEGER NOT NULL, camera TEXT NOT NULL,"
              " kirdi INTEGER NOT NULL, chiqdi INTEGER NOT NULL,"
              " navbat_max INTEGER NOT NULL, kutish_max REAL NOT NULL,"
              " PRIMARY KEY (ts, camera))")
    c.execute("INSERT INTO metrics VALUES (60,'zal',1,0,0,0)")
    c.commit()
    c.close()
    db = Database(eski_db)
    agg = asosiy.MinuteAgg(db, "zal")
    for sek, kadrda in ((120, 2), (130, 5), (150, 3), (185, 1)):
        agg.update(sek, 0, 0, 0, 0.0, kadrda)
    agg.flush()
    rep = db.hisobot(0, 10_000)["zal"]
    tekshir("eski baza ochildi, eski qator saqlandi", rep["kirdi"] == 1, str(rep))
    tekshir("daqiqadagi eng ko'p odam soni yozildi", rep["kadrda_max"] == 5, str(rep))
    tekshir("har daqiqa alohida qator",
            db._q("SELECT ts,kadrda_max FROM metrics WHERE ts>=120 ORDER BY ts")
            == [(120, 5), (180, 1)])
    db._conn.close()

    # indeks o'chiq: ilgari yozilgan namunalar muddati o'tgach o'chadi
    thumbs = os.path.join(vaqt, "thumbs")
    eski_kun = (dt.date.today() - dt.timedelta(days=30)).strftime("%Y%m%d")
    bugun = dt.date.today().strftime("%Y%m%d")
    for k in (eski_kun, bugun):
        os.makedirs(os.path.join(thumbs, k))
        open(os.path.join(thumbs, k, "1.jpg"), "wb").write(b"x")
    idb = os.path.join(vaqt, "odamlar.db")
    c = sqlite3.connect(idb)
    c.execute("CREATE TABLE persons (id INTEGER PRIMARY KEY, ts INTEGER, camera TEXT)")
    import time as _t  # noqa: E402
    c.execute("INSERT INTO persons (ts,camera) VALUES (?,?)", (int(_t.time()) - 30 * 86400, "zal"))
    c.execute("INSERT INTO persons (ts,camera) VALUES (?,?)", (int(_t.time()), "zal"))
    c.commit()
    c.close()
    qoldiq_tozala(idb, thumbs, 14)
    c = sqlite3.connect(idb)
    qoldi = c.execute("SELECT COUNT(*) FROM persons").fetchone()[0]
    c.close()
    tekshir("eski namuna rasmlari o'chdi, yangisi qoldi", os.listdir(thumbs) == [bugun])
    tekshir("eski namuna qatorlari o'chdi", qoldi == 1, str(qoldi))
    yoq = os.path.join(vaqt, "yoq.db")
    qoldiq_tozala(yoq, os.path.join(vaqt, "yoq_papka"), 14)
    tekshir("indeks hech qachon bo'lmagan bo'lsa baza yaratilmaydi", not os.path.exists(yoq))

# ---------------------------------------------------------------- 4c. faqat hodim
print("4c. Faqat hodim davomati: xaridor yozilmaydi")
import numpy as np  # noqa: E402

from storage.person_index import PersonIndex, TrackBuffer  # noqa: E402


class _SoxtaHodimlar:
    """Kesmaning birinchi pikseli 255 bo'lsa «Ali», aks holda notanish."""

    def tani(self, img, chegara=None):
        return ("Ali", 0.9) if int(img[0, 0, 0]) == 255 else (None, 0.1)


with tempfile.TemporaryDirectory() as vaqt:
    thumbs = os.path.join(vaqt, "thumbs")
    pi = PersonIndex(os.path.join(vaqt, "o.db"), thumbs, faqat_hodim=True)
    tb = TrackBuffer(pi, "zal", oraliq=8.0, hodimlar=_SoxtaHodimlar())
    hodim_k = np.full((40, 20, 3), 255, np.uint8)
    xaridor_k = np.zeros((40, 20, 3), np.uint8)
    for t in (1000.0, 1009.0, 1018.0):
        tb.yangila(1, None, hodim_k, 800, t)       # hodim
        tb.yangila(2, None, xaridor_k, 800, t)     # xaridor
    qatorlar = pi._conn.execute(
        "SELECT hodim, length(emb), thumb FROM persons").fetchall()
    tekshir("faqat hodim qatorlari yozildi (xaridor yo'q)",
            qatorlar == [("Ali", 0, "")] * 3, str(qatorlar))
    fayllar = [f for _, _, fs in os.walk(thumbs) for f in fs]
    tekshir("diskka birorta rasm yozilmadi", fayllar == [], str(fayllar))
    dav = pi.davomat(0, 2000)
    tekshir("davomat: keldi/ketdi vaqti chiqadi",
            len(dav) == 1 and (dav[0]["ism"], dav[0]["keldi"], dav[0]["ketdi"])
            == ("Ali", 1000, 1018), str(dav))
    tekshir("xaridor 'notanish' bo'lib sanaladi (xotirada)",
            sum(1 for v in tb._t.values() if v.get("hodim") is None) == 1)
    tekshir("rasm bo'yicha qidiruv bo'sh qaytadi (xato bermaydi)",
            pi.qidir(np.ones(8, np.float32), 0, 2000) == [])
    pi._conn.close()

    # to'liq rejim avvalgidek: hamma odam rasm bilan yoziladi
    pt = PersonIndex(os.path.join(vaqt, "t.db"), os.path.join(vaqt, "tt"))
    tt = TrackBuffer(pt, "zal", oraliq=8.0, hodimlar=_SoxtaHodimlar())
    e = np.ones(8, np.float32) / np.sqrt(8)
    tt.yangila(1, e, hodim_k, 800, 1000.0)
    tt.yangila(2, e, xaridor_k, 800, 1000.0)
    n = pt._conn.execute("SELECT COUNT(*), SUM(thumb!='') FROM persons").fetchone()
    tekshir("to'liq indeks rejimi o'zgarmadi (2 odam, 2 rasm)", tuple(n) == (2, 2), str(n))
    pt._conn.close()

# ---------------------------------------------------------------- 5. bulut va bot
print("5. Bulut manzili va bot nomi")
with tempfile.TemporaryDirectory() as vaqt:
    asl_papka, asl_env = qurilma.PAPKA, os.environ.pop("BULUT_URL", None)
    qurilma.PAPKA = vaqt
    try:
        tekshir("standart bulut manzili YO'Q", qurilma._bulut_manzil() == "")
        tekshir("bot.txt yo'q: bot nomi bo'sh", qurilma.bot_nomi({}) == "")
        open(os.path.join(vaqt, "bulut.txt"), "w", encoding="utf-8").write(
            "https://meniki.example/\n")
        tekshir("bulut.txt o'qiladi", qurilma._bulut_manzil() == "https://meniki.example")
        open(os.path.join(vaqt, "bulut.txt"), "w", encoding="utf-8").write("ftp://x\n")
        tekshir("https bo'lmagan manzil olinmaydi", qurilma._bulut_manzil() == "")
        open(os.path.join(vaqt, "bot.txt"), "w", encoding="utf-8-sig").write("@Mening_bot\n")
        tekshir("bot.txt o'qiladi (BOM bilan ham)", qurilma.bot_nomi({}) == "@Mening_bot")
        tekshir("bulut aytgan bot ustun", qurilma.bot_nomi({"bot": "Bulut_bot"}) == "@Bulut_bot")
        tekshir("noto'g'ri bot nomi olinmaydi", qurilma.bot_nomi({"bot": "a b<script>"}) == "@Mening_bot"
                or qurilma.bot_nomi({"bot": "a b<script>"}) == "")
        os.environ["BULUT_URL"] = "https://env.example/"
        tekshir("BULUT_URL ustun", qurilma._bulut_manzil() == "https://env.example")
    finally:
        qurilma.PAPKA = asl_papka
        os.environ.pop("BULUT_URL", None)
        if asl_env:
            os.environ["BULUT_URL"] = asl_env

# ---------------------------------------------------------------- 7. obuna
print("7. Obuna faol emas — tahlil to'xtab TURADI (o'chib-yonmaydi)")
import time as _vaqt  # noqa: E402

import requests as _req  # noqa: E402

tekshir("aniq False -> faol emas", qurilma.obuna_faolmi({"faol": False}) is False)
tekshir("aniq True -> faol", qurilma.obuna_faolmi({"faol": True}, False) is True)
tekshir("tushunarsiz javob -> oldingi holat",
        qurilma.obuna_faolmi({}, False) is False and qurilma.obuna_faolmi(None) is True
        and qurilma.obuna_faolmi({"faol": "yoq"}, True) is True)


class _SoxtaTahlil:
    def __init__(self):
        self.ishlayapti, self.boshlandi, self.toxtadi = False, 0, 0

    def ishlayaptimi(self):
        return self.ishlayapti

    def boshla(self):
        if not self.ishlayapti:
            self.ishlayapti, self.boshlandi = True, self.boshlandi + 1

    def toxtat(self):
        if self.ishlayapti:
            self.toxtadi += 1
        self.ishlayapti = False


class _Javob:
    def __init__(self, d):
        self.d = d

    def json(self):
        return self.d


def aylantir(faollar, qadamlar=40):
    """qurilma.main() ni soxta bulut bilan aylantiradi (har qadam = 3 soniya).
    faollar — ketma-ket heartbeat javoblari; "uzilish" = bulutga ulanib bo'lmadi."""
    soat, hb, qadam, tah = [1000.0], [0], [0], _SoxtaTahlil()

    def get(url, **kw):
        return _Javob({"sozlama": None, "job": None})

    def post(url, **kw):
        if url.endswith("/device/heartbeat"):
            f = faollar[min(hb[0], len(faollar) - 1)]
            hb[0] += 1
            if f == "uzilish":
                raise _req.ConnectionError("sinov: bulut yo'q")
            return _Javob({"ok": True, "faol": f})
        return _Javob({})

    def sleep(s):
        soat[0] += s
        qadam[0] += 1
        if qadam[0] >= qadamlar:
            raise KeyboardInterrupt

    asl = (_req.get, _req.post, _vaqt.sleep, _vaqt.time, qurilma.Tahlil,
           qurilma.yagona_nusxa, qurilma.BULUT)
    with tempfile.TemporaryDirectory() as vaqt:
        os.chdir(vaqt)
        try:
            qurilma.holat_yoz({"device_id": "ucSINOV", "token": "tok",
                               "nvr": {"ip": "10.0.0.5", "user": "a", "pass": "p"}})
            open("config.yaml", "w", encoding="utf-8").write("cameras: {}\n")
            _req.get, _req.post, _vaqt.sleep = get, post, sleep
            _vaqt.time = lambda: soat[0]
            qurilma.Tahlil = lambda: tah
            qurilma.yagona_nusxa = lambda *a, **k: object()
            qurilma.BULUT = "https://sinov.example"
            try:
                qurilma.main()
            except KeyboardInterrupt:
                pass
        finally:
            (_req.get, _req.post, _vaqt.sleep, _vaqt.time, qurilma.Tahlil,
             qurilma.yagona_nusxa, qurilma.BULUT) = asl
            os.chdir(ILDIZ)
    return tah.boshlandi, tah.toxtadi, hb[0]


b, t_, n = aylantir([False])
tekshir("doim faol emas: tahlil bir marta ham ishga tushmaydi",
        (b, t_) == (0, 0) and n >= 3, f"boshlandi={b} to'xtadi={t_} heartbeat={n}")
b, t_, n = aylantir([True])
tekshir("doim faol: bir marta ishga tushadi, to'xtamaydi", (b, t_) == (1, 0), f"{b},{t_}")
b, t_, n = aylantir([True, False, False, True])
tekshir("faol -> emas -> emas -> faol: 1 marta to'xtab, qayta tushadi",
        (b, t_) == (2, 1), f"boshlandi={b} to'xtadi={t_} heartbeat={n}")
b, t_, n = aylantir(["uzilish"])
tekshir("bulut uzilgan: tahlil ishlayveradi", (b, t_) == (1, 0), f"{b},{t_}")
b, t_, n = aylantir([False, "uzilish", "uzilish"])
tekshir("faol emas, keyin aloqa uzildi: to'xtaganicha turadi", (b, t_) == (0, 0), f"{b},{t_}")

# ---------------------------------------------------------------- 8. videoyozgichni topish
print("8. Videoyozgichni topish")


class _Xttp:
    def __init__(self, kod, matn=""):
        self.status_code, self.text = kod, matn


XML = ("<StreamingChannelList><StreamingChannel><id>101</id></StreamingChannel>"
       "<StreamingChannel><id>102</id></StreamingChannel>"
       "<StreamingChannel><id>201</id></StreamingChannel></StreamingChannelList>")
asl_get = _req.get
try:
    _req.get = lambda url, **kw: _Xttp(200, XML)
    tekshir("ISAPI javobidan kanallar o'qiladi", qurilma.isapi_sinov("x", "a", "p") == ("ok", [1, 2]))
    _req.get = lambda url, **kw: _Xttp(401, "<userCheck><statusString>Unauthorized</statusString></userCheck>")
    tekshir("401 -> parol xato", qurilma.isapi_sinov("x", "a", "p") == ("parol", []))
    _req.get = lambda url, **kw: _Xttp(401, "<userCheck><lockStatus>lock</lockStatus><unlockTime>1800</unlockTime></userCheck>")
    tekshir("401 + lock -> qulflangan", qurilma.isapi_sinov("x", "a", "p") == ("qulf", []))
    _req.get = lambda url, **kw: _Xttp(404, "yo'q")
    tekshir("boshqa qurilma -> yo'q", qurilma.isapi_sinov("x", "a", "p") == ("yoq", []))

    def _uzilgan(url, **kw):
        raise _req.ConnectionError("yo'q")
    _req.get = _uzilgan
    tekshir("javob bermasa -> yo'q", qurilma.isapi_sinov("x", "a", "p") == ("yoq", []))
finally:
    _req.get = asl_get

asl_sinov, asl_nomzod, asl_tarmoq = qurilma.isapi_sinov, qurilma.nomzodlar, qurilma.lokal_tarmoqlar
qurilma.lokal_tarmoqlar = lambda: ["192.168.0"]
chaqirildi = []


def _soxta_tarmoq(javoblar):
    qurilma.nomzodlar = lambda: (chaqirildi.append("skan") or list(javoblar))
    qurilma.isapi_sinov = lambda ip, login, parol: javoblar.get(ip, ("yoq", []))


try:
    _soxta_tarmoq({"192.168.0.1": ("yoq", []), "192.168.0.20": ("ok", [1]),
                   "192.168.0.64": ("ok", list(range(1, 13))), "192.168.0.21": ("ok", [1])})
    ip, kan, tx = qurilma.nvr_top("admin", "p")
    tekshir("skanda eng ko'p kanalli qurilma tanlanadi (kamera emas, videoyozgich)",
            ip == "192.168.0.64" and len(kan) == 12, f"{ip} {kan}")
    chaqirildi.clear()
    ip, kan, tx = qurilma.nvr_top("admin", "p", "192.168.0.20")
    tekshir("manzil qo'lda berilsa skan qilinmaydi", ip == "192.168.0.20" and not chaqirildi)

    with tempfile.TemporaryDirectory() as vaqt:
        os.chdir(vaqt)
        try:
            r = qurilma.job_nvr_sozlash({"login": "admin", "parol": "p"})
            tekshir("topilsa: manzil va kameralar qaytadi",
                    r.get("ok") and r["ip"] == "192.168.0.64" and len(r["kameralar"]) == 12)
            tekshir("topilgan manzil qurilmada saqlanadi",
                    qurilma.holat_ol().get("nvr", {}).get("ip") == "192.168.0.64")
            _soxta_tarmoq({"192.168.0.64": ("parol", [])})
            r = qurilma.job_nvr_sozlash({"login": "admin", "parol": "xato"})
            tekshir("parol xato: aniq aytiladi",
                    r["ok"] is False and "192.168.0.64" in r["xabar"] and "parol noto'g'ri" in r["xabar"], r["xabar"])
            _soxta_tarmoq({"192.168.0.64": ("qulf", [])})
            r = qurilma.job_nvr_sozlash({"login": "admin", "parol": "xato"})
            tekshir("qulflangan: aniq aytiladi", r["ok"] is False and "qulflangan" in r["xabar"], r["xabar"])
            _soxta_tarmoq({"192.168.0.1": ("yoq", [])})
            r = qurilma.job_nvr_sozlash({"login": "admin", "parol": "p"})
            tekshir("topilmasa: qaysi tarmoq tekshirilgani aytiladi",
                    r["ok"] is False and "192.168.0.x" in r["xabar"] and "qo'lda" in r["xabar"], r["xabar"])
            r = qurilma.job_nvr_sozlash({"login": "admin", "parol": "p", "ip": "10.9.9.9"})
            tekshir("berilgan manzil javob bermasa: o'sha manzil aytiladi",
                    r["ok"] is False and "10.9.9.9" in r["xabar"], r["xabar"])
        finally:
            os.chdir(ILDIZ)
finally:
    qurilma.isapi_sinov, qurilma.nomzodlar, qurilma.lokal_tarmoqlar = asl_sinov, asl_nomzod, asl_tarmoq

tarmoqlar = qurilma.lokal_tarmoqlar()
tekshir("lokal tarmoqlar aniqlanadi (127.x va 169.254.x siz)",
        isinstance(tarmoqlar, list) and all(not t.startswith(("127.", "169.254")) for t in tarmoqlar),
        str(tarmoqlar))

# ---------------------------------------------------------------- 6. video (ixtiyoriy)
if "--video" in sys.argv:
    print("6. Sinov videosi: piksel va nisbiy chiziq bir xil sanaydimi")
    video = os.path.join(ILDIZ, "sinov_video.mp4")
    if not os.path.exists(video):
        tekshir("sinov_video.mp4 bor", False, "avval tools/make_test_video.py")
    else:
        natija = {}
        with tempfile.TemporaryDirectory() as vaqt:
            for nom, chiziq in (("piksel", [[480, 0], [480, 540]]),
                                ("nisbiy", [[0.5, 0.0], [0.5, 1.0]])):
                yol = os.path.join(vaqt, f"{nom}.yaml")
                yaml.safe_dump({
                    "cameras": {"sinov": {"source": video, "fps": 5, "line": chiziq}},
                    "telegram": {"token": "", "chat_id": ""},
                    "db": os.path.join(vaqt, f"{nom}.db"),
                    "arxiv": os.path.join(vaqt, "arxiv"),
                    "odam_indeks": False, "rules": []}, open(yol, "w", encoding="utf-8"))
                chiq = subprocess.run([sys.executable, "main.py", "--config", yol],
                                      capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", timeout=600, cwd=ILDIZ)
                m = re.search(r"YAKUN: kirdi=(\d+) chiqdi=(\d+)", chiq.stdout)
                natija[nom] = (int(m.group(1)), int(m.group(2))) if m else None
                tekshir(f"{nom}: yurgizildi", m is not None,
                        (chiq.stdout + chiq.stderr)[-400:])
                tekshir(f"{nom}: lokal server ochilmadi",
                        "Lokal Mini App serveri o'chiq" in chiq.stdout)
        print(f"     natija: {natija}")
        tekshir("odam sanaldi (0 emas)", bool(natija.get("piksel")) and sum(natija["piksel"]) > 0)
        tekshir("piksel = nisbiy", natija.get("piksel") == natija.get("nisbiy"), str(natija))

print(f"\nNATIJA: {len(OTDI)}/{len(OTDI) + len(YIQILDI)} o'tdi")
if YIQILDI:
    print("YIQILGANLAR:", "; ".join(YIQILDI))
sys.exit(1 if YIQILDI else 0)
