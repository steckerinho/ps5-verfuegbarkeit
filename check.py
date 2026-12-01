#!/usr/bin/env python3
"""
PS5-Verfügbarkeit – Prüfung für GitHub Actions.
Läuft alle paar Minuten, prüft jede Produktseite einmal und schreibt
web/status.json. Die Webseite (web/index.html) zeigt diese Datei an.
Wird eine Konsole neu verfügbar, kommt eine Push-Nachricht über ntfy.
"""
import gzip, json, os, random, re, time, urllib.error, urllib.request, zlib
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "ps5-daniel-0165aa")   # leer = kein Push

# Produktseiten: Im Browser die Seite der gewünschten PS5 im Shop öffnen,
# Adresse kopieren und hier einfügen. Der Shop wird an der Adresse erkannt.
# Einträge mit leerer URL werden übersprungen.
PRODUKTE = [
    # (Kategorie, Shop, Variante, Produktseite)
    # ===================== PS5 DIGITAL (ohne Laufwerk) =====================
    ("Digital", "PlayStation Store (Sony)", "Digital Edition 825 GB",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01916_79-PS5DIGITALKKBAEE"),
    ("Digital", "PlayStation Store (Sony)", "Digital Edition (Slim)",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITAL3PVB7E"),
    ("Digital", "PlayStation Store (Sony)", "Digital 825 GB + 2 Controller",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01916_79-PS5DIGITAL2TALIE"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) + 2 Controller",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITALBHM35E"),
    ("Digital", "PlayStation Store (Sony)", "Digital – EA SPORTS FC 26 Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01916_79-PS5DIGITALNKV6OE"),
    ("Digital", "PlayStation Store (Sony)", "Digital – Fortnite Blühendes Chaos Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01916_79-PS5DIGITALKBNIIE"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) – ASTRO BOT Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITAL45YE5E"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) – Call of Duty BO6 Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITAL45KHKE"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) – Fortnite Cobalt Star Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITALCQQI7E"),
    ("Digital", "PlayStation Store (Sony)", "Digital – Marvel's Wolverine Limited Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01916_79-PS5DIGITALSLOSSE"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) – 30-Jahre-Jubiläum Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01834_87-PS5DIGITAL2B3XVE"),
    ("Digital", "PlayStation Store (Sony)", "Digital (Slim) – generalüberholt",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE00234_23-PS5GRADEDDMBTOTE"),
    ("Digital", "MediaMarkt", "Digital (Slim) + 2. Controller",
     "https://www.mediamarkt.de/de/product/_sony-playstationr5-digital-edition-slim-bundle-mit-zweitem-dualsensetm-wireless-controller-2917490.html"),
    ("Digital", "Saturn", "Digital (Slim) + 2. Controller",
     "https://www.saturn.de/de/product/_sony-playstationr5-digital-edition-slim-bundle-mit-zweitem-dualsensetm-wireless-controller-2917490.html"),
    ("Digital", "Saturn", "Digital + 2 Controller",
     "https://www.saturn.de/de/product/_sony-1000050120-168296498.html"),
    ("Digital", "Coolblue", "Slim Digital",
     "https://www.coolblue.de/produkt/941836/playstation-5-slim-digital-edition.html"),
    ("Digital", "Galaxus", "Slim Digital",
     "https://www.galaxus.de/de/product/sony-playstation-5-slim-digital-edition-spielkonsole-39726222"),
    ("Digital", "Caseking", "Slim Digital 825 GB",
     "https://www.caseking.de/sony-playstation-5-slim-digital-edition-825-gb-white/KSSP-006.html"),
    # ===================== PS5 MIT LAUFWERK (Disc) =====================
    ("Disc", "PlayStation Store (Sony)", "PS5 1 TB",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01929_59-PS5CONSOLEHB2OYE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim)",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5CONSOLEDECL5E"),
    ("Disc", "PlayStation Store (Sony)", "PS5 1 TB + 2 Controller",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01929_59-PS5CONSOLETAPQ3E"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) + 2 Controller",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5CONSOLEXQCDWE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 1 TB – EA SPORTS FC 26 Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01929_59-PS5CONSOLEKOMN4E"),
    ("Disc", "PlayStation Store (Sony)", "PS5 1 TB – Fortnite Blühendes Chaos Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01929_59-PS5CONSOLETBMPGE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – ASTRO BOT Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5ASTROBO5LQOTE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – Call of Duty BO6 Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5COD6BASNQZJTE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – Fortnite Cobalt Star Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5FORTNIT3TFSFE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – Ghost of Yōtei Gold Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5GOYGOLDYZWIJE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – PS Plus Premium 24 Monate Bundle",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01835_51-PS5PSPLUSSC2SDGE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 – generalüberholt",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01840_63-PS5GRADEDCEC7XZE"),
    ("Disc", "PlayStation Store (Sony)", "PS5 (Slim) – generalüberholt",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE00233_59-PS5GRADEDCLIZSLE"),
    ("Disc", "Coolblue", "Slim Disc Edition",
     "https://www.coolblue.de/produkt/941835/playstation-5-slim-disc-edition.html"),
    ("Disc", "Galaxus", "Slim Disc Edition",
     "https://www.galaxus.de/de/product/sony-playstation-5-slim-disc-edition-spielkonsole-39726201"),
    # ===================== PS5 PRO =====================
    ("Pro", "PlayStation Store (Sony)", "PS5 Pro",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01847_03-PS5PROBASEB2ZIVE"),
    ("Pro", "PlayStation Store (Sony)", "PS5 Pro 2 TB",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE01942_39-PS5PROCHASASIRSE"),
    ("Pro", "PlayStation Store (Sony)", "PS5 Pro – generalüberholt",
     "https://www.playstation.com/api/pdp-redirect/?locale=de-de&id=PSD001-PSDE00356_47-RECERTIFIE3YQNSE"),
    ("Pro", "MediaMarkt", "PS5 Pro",
     "https://www.mediamarkt.de/de/product/_sony-playstationr5-pro-konsole-2957869.html"),
    ("Pro", "Saturn", "PS5 Pro",
     "https://www.saturn.de/de/product/_sony-playstationr5-pro-konsole-2957869.html"),
    ("Pro", "EP: Electronic Partner", "PS5 Pro 2 TB",
     "https://www.ep.de/p/1502185/playstation-5-pro-digital-2tb"),
    ("Pro", "EP: Electronic Partner", "PS5 Pro 2 TB (Art. 1464420)",
     "https://www.ep.de/p/1464420/playstation-5-pro-digital-2tb"),
    ("Pro", "Coolblue", "PS5 Pro",
     "https://www.coolblue.de/produkt/954519/playstation-5-pro-digital-edition.html"),
    ("Pro", "Alternate", "PS5 Pro 2 TB",
     "https://www.alternate.de/Sony-Interactive-Entertainment/PlayStation-5-Pro-2-TB-E-Chassis-Spielkonsole/html/product/100160951"),
    ("Pro", "Galaxus", "PS5 Pro 2 TB",
     "https://www.galaxus.de/de/product/sony-playstation-5-pro-2-tb-spielkonsole-49618254"),
    # Weitere Seiten einfach so ergänzen:
    # ("Digital" / "Disc" / "Pro", "Shopname", "Variante", "https://..."),
]

# =====================================================================
# ERKENNUNG
# =====================================================================

# Erkennungsmerkmale pro Shop (Kleinbuchstaben). Zuerst wird die
# maschinenlesbare Angabe (schema.org "availability") ausgewertet,
# erst wenn die fehlt, diese Textmuster.
SHOP_MUSTER = {
    "playstation.com": {
        "ja":   ["in den warenkorb", "add to cart"],
        "nein": ["zurzeit nicht verfügbar", "derzeit nicht vorrätig", "nicht verfügbar",
                 "ausverkauft", "kommt bald", "out of stock"],
    },
    "amazon.": {
        "ja":   ['id="add-to-cart-button"', 'id="buy-now-button"'],
        "nein": ["derzeit nicht verfügbar", "currently unavailable",
                 'id="outofstock"'],
    },
    "mediamarkt.": {
        "ja":   ["in den warenkorb"],
        "nein": ["dieser artikel ist aktuell nicht verfügbar", "leider keine lieferung möglich",
                 "nicht verfügbar", "ausverkauft", "leider nicht lieferbar",
                 "bald wieder verfügbar"],
    },
    "saturn.": {
        "ja":   ["in den warenkorb"],
        "nein": ["dieser artikel ist aktuell nicht verfügbar", "leider keine lieferung möglich",
                 "nicht verfügbar", "ausverkauft", "leider nicht lieferbar",
                 "bald wieder verfügbar"],
    },
    "otto.de": {
        "ja":   ["in den warenkorb", "lieferbar - in"],
        "nein": ["ausverkauft", "nicht mehr lieferbar", "nicht verfügbar"],
    },
    "alternate.": {
        "ja":   ["in den warenkorb", "auf lager"],
        "nein": ["ausverkauft", "artikel kann derzeit nicht gekauft werden"],
    },
    "euronics.": {
        "ja":   ["in den warenkorb"],
        "nein": ["ausverkauft", "nicht verfügbar", "nicht lieferbar"],
    },
    "coolblue.": {
        "ja":   ["in den warenkorb", "morgen bei dir"],
        "nein": ["momentan ausverkauft", "vorübergehend ausverkauft", "nicht mehr lieferbar"],
    },
    "cyberport.": {
        "ja":   ["in den warenkorb", "sofort verfügbar"],
        "nein": ["nicht verfügbar", "ausverkauft", "nicht lieferbar"],
    },
    "expert.de": {
        "ja":   ["in den warenkorb"],
        "nein": ["ausverkauft", "nicht verfügbar", "online nicht verfügbar"],
    },
    "galaxus.": {
        "ja":   ["in den warenkorb", "an lager", "stück an lager"],
        "nein": ["momentan nicht an lager", "currently out of stock",
                 "nicht mehr lieferbar", "kein liefertermin"],
    },
    "ep.de": {
        "ja":   ["in den warenkorb"],
        "nein": ["zur zeit nicht lieferbar", "nicht lieferbar", "ausverkauft"],
    },
    "caseking.": {
        "ja":   ["in den warenkorb", "add to cart", "auf lager"],
        "nein": ["nicht auf lager", "out of stock", "ausverkauft", "nicht lieferbar"],
    },
    "gamestop.": {
        "ja":   ["in den warenkorb"],
        "nein": ["ausverkauft", "nicht verfügbar", "nicht vorrätig"],
    },
}
STANDARD_MUSTER = {
    "ja":   ["in den warenkorb", "add to cart"],
    "nein": ["ausverkauft", "nicht verfügbar", "nicht lieferbar", "out of stock"],
}

# Hinweise darauf, dass der Shop die Abfrage abgewiesen hat (Bot-Schutz).
# Dann wird NICHT versucht, den Schutz zu umgehen – der Status wird
# als "blockiert" angezeigt.
BLOCK_MUSTER = ["captcha", "are you a robot", "bist du ein roboter",
                "access denied", "cf-chl", "challenge-platform",
                "request unsuccessful", "pardon our interruption"]

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def muster_fuer(url):
    host = urlparse(url).netloc.lower()
    for teil, m in SHOP_MUSTER.items():
        if teil in host:
            return m
    return STANDARD_MUSTER


def seite_laden(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Cache-Control": "no-cache",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            code, daten, enc, ziel = r.status, r.read(), r.headers.get("Content-Encoding", ""), r.geturl()
    except urllib.error.HTTPError as e:
        code, daten, enc, ziel = e.code, e.read() or b"", e.headers.get("Content-Encoding", ""), url
    if enc == "gzip":
        daten = gzip.decompress(daten)
    elif enc == "deflate":
        daten = zlib.decompress(daten)
    return code, daten.decode("utf-8", errors="replace"), ziel


SCHEMA_RE = re.compile(r'"availability"\s*:\s*"(?:https?://schema\.org/)?(\w+)"', re.I)
SCHEMA_META_RE = re.compile(
    r'itemprop=["\']availability["\'][^>]*(?:href|content)=["\'](?:https?://schema\.org/)?(\w+)', re.I)


def sony_auswerten(url, ziel, text):
    """Eigene Erkennung für Sonys Shop: dort steht in den Daten immer „InStock“,
    entscheidend ist der Kauf-Button des Produkts und die Seitenbeschreibung."""
    m = re.search(r"(PSD\d{3}-[A-Z0-9_]+-[A-Z0-9]+)", url)
    pid = m.group(1) if m else ""
    if "/product/" not in ziel:
        return "nein", "Produkt im Sony-Shop derzeit nicht gelistet"
    meta = re.search(r'<meta name="description" content="([^"]*)"', text)
    if meta and "nicht vorrätig" in meta.group(1).lower():
        return "nein", "Sony: „Derzeit nicht vorrätig“"
    cta = re.search(r"GameCTA:([A-Z_]+):[A-Z_]+:" + re.escape(pid), text) if pid else None
    if cta:
        if cta.group(1) in ("UNAVAILABLE", "NOT_AVAILABLE", "OUT_OF_STOCK", "SOLD_OUT"):
            return "nein", f"Sony: Kauf-Button {cta.group(1)}"
        return "ja", f"Sony: Kauf-Button {cta.group(1)}"
    return "unklar", "Sony-Seite ohne erkennbaren Kauf-Button"


def auswerten(url, code, text):
    """Gibt (zustand, detail) zurück. zustand: ja | nein | blockiert | unklar"""
    t = text.lower()
    if code in (403, 429, 503) or any(b in t for b in BLOCK_MUSTER):
        return "blockiert", f"Shop hat Abfrage abgewiesen (HTTP {code})"
    if code == 404:
        return "unklar", "Seite nicht gefunden (404) – URL prüfen"
    if code >= 400:
        return "unklar", f"HTTP-Fehler {code}"

    # 1) schema.org-Angabe (zuverlässigste Quelle)
    werte = [w.lower() for w in SCHEMA_RE.findall(text) + SCHEMA_META_RE.findall(text)]
    if werte:
        if any(w in ("instock", "limitedavailability", "onlineonly", "instoreonly") for w in werte):
            return "ja", "schema.org: " + ", ".join(sorted(set(werte)))
        if any(w in ("outofstock", "soldout", "discontinued", "preorder", "backorder") for w in werte):
            return "nein", "schema.org: " + ", ".join(sorted(set(werte)))

    # 2) Textmuster
    m = muster_fuer(url)
    nein = next((p for p in m["nein"] if p in t), None)
    ja = next((p for p in m["ja"] if p in t), None)
    if nein:
        return "nein", f'Text: „{nein}“'
    if ja:
        return "ja", f'Text: „{ja}“'
    return "unklar", "Kein Hinweis gefunden – Seite evtl. per JavaScript geladen"


def push(titel, text, url):
    if not NTFY_TOPIC:
        return
    try:
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}", data=text.encode("utf-8"),
            headers={"Title": titel.encode("utf-8").decode("latin-1", "ignore"),
                     "Priority": "urgent", "Tags": "video_game", "Click": url})
        urllib.request.urlopen(req, timeout=10).close()
    except Exception as e:
        print("Push fehlgeschlagen:", e)


def main():
    vorher = {}
    try:
        with open("vorher/status.json", encoding="utf-8") as f:
            for p in json.load(f)["produkte"]:
                vorher[p["url"]] = p
    except Exception:
        pass

    jetzt = datetime.now(ZoneInfo("Europe/Berlin"))
    ergebnisse = []
    for kategorie, name, modell, url in PRODUKTE:
        url = url.strip()
        if not url:
            continue
        try:
            code, text, ziel = seite_laden(url)
            if code < 400 and "playstation.com" in urlparse(url).netloc and "pdp-redirect" in url:
                zustand, detail = sony_auswerten(url, ziel, text)
            elif urlparse(ziel).netloc.lower() != urlparse(url).netloc.lower():
                # Shop leitet auf eine andere Seite um (z. B. Infoseite statt Shop)
                zustand, detail = "unklar", "Shop leitet auf andere Seite um – derzeit kein Shop-Angebot"
            else:
                zustand, detail = auswerten(url, code, text)
        except Exception as e:
            zustand, detail = "unklar", f"Fehler: {type(e).__name__}"
        alt = vorher.get(url, {})
        seit = alt.get("seit", "") if zustand == alt.get("zustand") else jetzt.strftime("%d.%m. %H:%M")
        ergebnisse.append(dict(kategorie=kategorie, name=name, modell=modell, url=url, zustand=zustand,
                               detail=detail, seit=seit))
        print(f"{zustand:10} {name} – {modell}  ({detail})")
        if zustand == "ja" and alt.get("zustand") != "ja":
            push(f"PS5 {kategorie} verfügbar: {name}", f"{modell} ist bei {name} verfügbar!", url)
        time.sleep(random.uniform(1, 3))

    os.makedirs("web", exist_ok=True)
    with open("web/status.json", "w", encoding="utf-8") as f:
        json.dump({"geprueft": jetzt.strftime("%d.%m.%Y %H:%M"),
                   "produkte": ergebnisse}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
