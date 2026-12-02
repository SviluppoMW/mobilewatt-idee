#!/usr/bin/env python3
"""Le idee del giorno per i Reel, dalle notizie dello scraper (notizie.py).

Dal 02/12/2026 (Tommaso: «la gente si gasa un botto quando si parla di quello che succede nel loro paese o nella loro
provincia») si tengono SOLO le notizie che parlano dell'Italia o di un paese europeo, e fra queste vanno avanti le
innovazioni (una tecnologia nuova, un primo impianto, una ricerca, un record) e i posti italiani con il loro nome
(regione, provincia, città). Al massimo CINQUE, al massimo due per fonte, mai una già proposta in un giorno precedente.

Legge il file più recente di notizie/ (quello appena scritto da notizie.py, qualunque data abbia) e scrive:
    idee.json         le idee di oggi (la pagina del piano le mostra in «Le idee di oggi»)
    idee-tutte.json   tutti i giorni, dal più recente (non si toglie mai niente)
    idee/<data>.json  la copia del giorno
"""
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

QUI = Path(__file__).resolve().parent
QUANTE, PER_FONTE = 5, 2
# Parole che sembrano posti e non lo sono: «Potenza» è la potenza elettrica, «Marche» le marche, «Wales» sta anche in
# «New South Wales» (Australia). Per questo non sono negli elenchi qui sotto, o ci sono solo dentro una frase.
# I riepiloghi di dati (titolo tutto maiuscolo, «INFODATA ENERGIA» di QualEnergia) non sono notizie.
RIEPILOGO = re.compile(r"infodata|rassegna|newsletter|weekly|settimana in breve", re.I)

# I posti italiani che si nominano: regioni e capoluoghi. Una notizia con il nome di un posto va più avanti di una che
# dice solo «Italia», perché chi ci abita la sente sua.
REGIONI = ["Piemonte", "Valle d'Aosta", "Lombardia", "Trentino", "Alto Adige", "Veneto", "Friuli", "Liguria",
           "Emilia", "Romagna", "Toscana", "Umbria", "nelle Marche", "delle Marche", "Regione Marche", "Lazio", "Abruzzo", "Molise", "Campania", "Puglia",
           "Basilicata", "Calabria", "Sicilia", "Sardegna"]
CITTA = ["Torino", "Aosta", "Milano", "Bergamo", "Brescia", "Como", "Varese", "Monza", "Pavia", "Cremona", "Mantova",
         "Trento", "Bolzano", "Venezia", "Verona", "Padova", "Vicenza", "Treviso", "Trieste", "Udine", "Genova",
         "La Spezia", "Bologna", "Modena", "Parma", "Reggio Emilia", "Ferrara", "Ravenna", "Rimini", "Firenze", "Pisa",
         "Livorno", "Siena", "Arezzo", "Lucca", "Perugia", "Terni", "Ancona", "Pesaro", "Roma", "Latina", "Viterbo",
         "Frosinone", "L'Aquila", "Pescara", "Chieti", "Campobasso", "Napoli", "Salerno", "Caserta", "Bari", "Taranto",
         "Brindisi", "Lecce", "Foggia", "Matera", "Catanzaro", "Reggio Calabria", "Cosenza", "Palermo",
         "Catania", "Messina", "Siracusa", "Cagliari", "Sassari", "Olbia", "Entracque", "Larderello"]
ITALIA = ["Italia", "Italy", "Italian", "italian", "italiano", "italiana", "italiani", "italiane", "Terna", "Arera",
          "Enel", "Eni", "Edison", "A2A", "Hera", "Iren", "Snam", "GSE", "Politecnico", "ENEA", "CNR", "Pnrr", "Macse"]
# paesi europei, in inglese e in italiano: nome da mostrare -> parole che lo riconoscono
EUROPA = {
    "Germania": ["Germany", "German", "Germania", "tedesc", "Berlin", "Bavaria", "Baviera"],
    "Francia": ["France", "French", "Francia", "frances", "Paris", "Parigi"],
    "Spagna": ["Spain", "Spanish", "Spagna", "spagnol", "Madrid", "Catalonia", "Andalusia"],
    "Portogallo": ["Portugal", "Portuguese", "Portogallo"],
    "Regno Unito": ["UK", "U.K.", "Britain", "British", "England", "Scotland", "Regno Unito", "London"],
    "Irlanda": ["Ireland", "Irish", "Irlanda"],
    "Paesi Bassi": ["Netherlands", "Dutch", "Olanda", "Paesi Bassi", "Rotterdam", "Amsterdam"],
    "Belgio": ["Belgium", "Belgian", "Belgio"],
    "Svizzera": ["Switzerland", "Swiss", "Svizzera"],
    "Austria": ["Austria", "Austrian"],
    "Danimarca": ["Denmark", "Danish", "Danimarca"],
    "Svezia": ["Sweden", "Swedish", "Svezia"],
    "Norvegia": ["Norway", "Norwegian", "Norvegia"],
    "Finlandia": ["Finland", "Finnish", "Finlandia"],
    "Polonia": ["Poland", "Polish", "Polonia"],
    "Grecia": ["Greece", "Greek", "Grecia"],
    "Europa": ["Europe", "European", "Europa", "europe", "EU ", "EU's", "UE ", "Bruxelles", "Brussels"],
}
INNOVAZIONE = re.compile(
    r"innovat|innovaz|breakthrough|prototyp|prototip|start-?up|unveil|launch|lancia|presenta|develop|svilupp|"
    r"first|world's|primo|prima |pilot|pilota|sperimenta|patent|brevett|research|ricerca|ricercator|universit|"
    r"record|new technology|nuova tecnologia|nuovo impianto|sodium|sodio|solid-state|stato solido|"
    r"perovskit|idrogeno verde|green hydrogen|gigafactory", re.I)


def parola(t, w):
    """w compare in t: i nomi propri come parola intera, le radici minuscole («tedesc») come inizio di parola."""
    w = w.strip()
    fine = r"(?![A-Za-zÀ-ÿ])" if w[0].isupper() else ""  # «Roma» non deve prendere «Romania», né «UK» «Ukraine»
    return re.search(r"(?<![A-Za-zÀ-ÿ])" + re.escape(w) + fine, t) is not None


def dove(n):
    """Il posto di cui parla la notizia: una città o regione italiana, «Italia», un paese europeo, o None."""
    t = f"{n['titolo']} {n.get('sommario', '')}"
    for w in CITTA + REGIONI:
        if parola(t, w):
            return w, 3
    if any(parola(t, w) for w in ITALIA):
        return "Italia", 2
    for paese, parole in EUROPA.items():
        if any(parola(t, w) for w in parole):
            return paese, 1
    # una fonte italiana che non nomina un altro paese parla quasi sempre dell'Italia
    return ("Italia", 2) if n.get("italia") else (None, 0)


def punti(n, vicino):
    t = f"{n['titolo']} {n.get('sommario', '')}"
    innov = len(set(m.group(0).lower() for m in INNOVAZIONE.finditer(t)))
    return n.get("punti", 0) + 8 * vicino + 5 * min(innov, 3)


def main():
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date().isoformat()
    file_notizie = sorted((QUI / "notizie").glob("*.json"))
    if not file_notizie:
        raise SystemExit("ESITO: FERMO. Nessun file in notizie/: notizie.py non ha scritto niente.")
    notizie = json.loads(file_notizie[-1].read_text())
    tutte = json.loads((QUI / "idee-tutte.json").read_text()) if (QUI / "idee-tutte.json").exists() else []
    tutte = [g for g in tutte if g["data"] != oggi]
    gia = {i["link"] for g in tutte for i in g["idee"]}

    candidate = []
    for n in notizie:
        if n["titolo"].isupper() or RIEPILOGO.search(n["titolo"]):
            continue
        posto, vicino = dove(n)
        if posto and n["link"] not in gia:
            candidate.append((punti(n, vicino), posto, n))
    candidate.sort(key=lambda c: -c[0])

    scelte, per_fonte = [], {}
    for _, posto, n in candidate:
        if per_fonte.get(n["fonte"], 0) >= PER_FONTE:
            continue
        sommario = n.get("sommario", "").strip()
        scelte.append({"titolo": n["titolo"], "fonte": n["fonte"], "link": n["link"], "uscita": n["data"][:10],
                       "dove": posto, "sommario": sommario[:320] + ("…" if len(sommario) > 320 else "")})
        per_fonte[n["fonte"]] = per_fonte.get(n["fonte"], 0) + 1
        if len(scelte) == QUANTE:
            break

    giorno = {"data": oggi, "idee": scelte}
    (QUI / "idee").mkdir(exist_ok=True)
    (QUI / "idee.json").write_text(json.dumps(giorno, ensure_ascii=False, indent=1) + "\n")
    (QUI / "idee" / f"{oggi}.json").write_text(json.dumps(giorno, ensure_ascii=False, indent=1) + "\n")
    (QUI / "idee-tutte.json").write_text(json.dumps([giorno] + tutte, ensure_ascii=False, indent=1) + "\n")
    print(f"Notizie da {file_notizie[-1].name}: {len(notizie)}, italiane o europee non ancora proposte: {len(candidate)}")
    for i in scelte:
        print(f"{i['dove']:14}  {i['fonte']:20}  {i['titolo']}")
    print("ESITO: OK" if scelte else "ESITO: ATTENZIONE, nessuna notizia italiana o europea oggi")


if __name__ == "__main__":
    main()
