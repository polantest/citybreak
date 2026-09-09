"""Szuka tanich lotow city-break (2 noce) z Krakowa i sprawdza mecze domowe klubow.

Zrodla danych:
- Ryanair farfnd v4 API (publiczne, bez klucza) - ceny lotow.
- football-data.org v4 API (darmowy klucz) - mecze domowe.
- Telegram Bot API - powiadomienia.
"""

import os
import sys
import time
from datetime import date, timedelta

import requests

from config import (
    DESTINATIONS,
    ORIGIN,
    STAY_NIGHTS,
    MONTHS_AHEAD,
    ALLOWED_OUT_WEEKDAYS,
    FOOTBALL_COMPETITIONS,
)

RYANAIR_URL = "https://services-api.ryanair.com/farfnd/v4/roundTripFares/{origin}/{dest}/cheapestPerDay"
FOOTBALL_API = "https://api.football-data.org/v4"
FOOTBALL_TOKEN = os.environ.get("FOOTBALL_DATA_TOKEN", "")
TELEGRAM_MAX_LEN = 3500  # zapas ponizej limitu Telegrama (4096 znakow)


def month_starts(n_months):
    today = date.today()
    result = []
    y, m = today.year, today.month
    for i in range(n_months):
        mm = m + i
        yy = y + (mm - 1) // 12
        mm2 = (mm - 1) % 12 + 1
        result.append(date(yy, mm2, 1))
    return result


def fetch_month_fares(origin, dest, month_start):
    url = RYANAIR_URL.format(origin=origin, dest=dest)
    params = {
        "outboundMonthOfDate": month_start.isoformat(),
        "currency": "PLN",
        "durationFrom": STAY_NIGHTS,
        "durationTo": STAY_NIGHTS,
    }
    try:
        r = requests.get(url, params=params, timeout=20)
        if r.status_code != 200:
            print(f"  [warn] {origin}->{dest} {month_start}: HTTP {r.status_code}")
            return []
        return r.json().get("outbound", {}).get("fares", [])
    except Exception as e:
        print(f"  [warn] {origin}->{dest} {month_start}: {e}")
        return []


def fetch_return_price_map(dest_code, months):
    """Cena Ryanaira w cheapestPerDay to TYLKO lot w jedna strone (zweryfikowane: identyczna
    cena niezaleznie od durationFrom/To). Zeby dostac prawdziwa cene w obie strony trzeba
    osobno pobrac loty powrotne (dest->ORIGIN) i zsumowac je z lotem w tam."""
    price_map = {}
    for month_start in months:
        for fare in fetch_month_fares(dest_code, ORIGIN, month_start):
            if fare.get("soldOut") or fare.get("unavailable"):
                continue
            price_map[fare["day"]] = fare["price"]["value"]
    return price_map


def find_cheap_flights():
    deals = []
    # +1 miesiac zapasu, bo data powrotu moze wypasc juz w kolejnym miesiacu
    months = month_starts(MONTHS_AHEAD + 1)
    for dest in DESTINATIONS:
        code = dest["iata"]
        print(f"Sprawdzam {dest['name']} ({code})...")
        return_prices = fetch_return_price_map(code, months)
        for month_start in months[:MONTHS_AHEAD]:
            fares = fetch_month_fares(ORIGIN, code, month_start)
            for fare in fares:
                if fare.get("soldOut") or fare.get("unavailable"):
                    continue
                out_date = date.fromisoformat(fare["day"])
                if out_date.weekday() not in ALLOWED_OUT_WEEKDAYS:
                    continue
                ret_date = out_date + timedelta(days=STAY_NIGHTS)
                return_price = return_prices.get(ret_date.isoformat())
                if return_price is None:
                    continue  # brak danych o locie powrotnym w tym dniu - pomijamy
                total_price = fare["price"]["value"] + return_price
                if total_price <= dest["max_price_pln"]:
                    deals.append({
                        "city": dest["name"],
                        "iata": code,
                        "price": total_price,
                        "out_date": out_date,
                        "ret_date": ret_date,
                        "clubs": dest.get("clubs", []),
                    })
    return deals


def build_team_id_lookup():
    """Pobiera liste druzyn z kilku najwazniejszych lig i buduje mape do dopasowania po nazwie."""
    if not FOOTBALL_TOKEN:
        print("[info] FOOTBALL_DATA_TOKEN nie ustawiony - pomijam sprawdzanie meczow")
        return []
    headers = {"X-Auth-Token": FOOTBALL_TOKEN}
    teams = []
    for comp in FOOTBALL_COMPETITIONS:
        try:
            r = requests.get(f"{FOOTBALL_API}/competitions/{comp}/teams", headers=headers, timeout=20)
            if r.status_code != 200:
                print(f"  [warn] kompetycja {comp}: HTTP {r.status_code} (byc moze poza darmowym planem)")
                continue
            for team in r.json().get("teams", []):
                teams.append((team["id"], team["name"], team.get("shortName") or team["name"]))
        except Exception as e:
            print(f"  [warn] kompetycja {comp}: {e}")
        time.sleep(6)  # limit darmowego planu: 10 zapytan / minute
    return teams


def find_team_id(club_name, teams):
    needle = club_name.lower()
    for team_id, name, short_name in teams:
        if needle in name.lower() or needle in short_name.lower():
            return team_id
    return None


def fetch_home_matches(team_id, date_from, date_to):
    """Pobiera WSZYSTKIE mecze domowe danej druzyny w calym oknie wyszukiwania (jedno zapytanie),
    zamiast odpytywac API osobno dla kazdej znalezionej oferty lotu."""
    headers = {"X-Auth-Token": FOOTBALL_TOKEN}
    try:
        r = requests.get(
            f"{FOOTBALL_API}/teams/{team_id}/matches",
            headers=headers,
            params={
                "dateFrom": date_from.isoformat(),
                "dateTo": date_to.isoformat(),
                "venue": "HOME",
            },
            timeout=20,
        )
        if r.status_code != 200:
            return []
        return r.json().get("matches", [])
    except Exception:
        return []
    finally:
        time.sleep(6)  # limit darmowego planu: 10 zapytan / minute


def match_in_range(matches, date_from, date_to):
    """Mecz liczy sie tylko w pelnym dniu pobytu, NIE w dniu przylotu ani wylotu
    (zbyt ryzykowne - moglibysmy nie zdazyc na/z meczu przez godziny lotu)."""
    for m in matches:
        match_date = date.fromisoformat(m["utcDate"][:10])
        if date_from < match_date < date_to:
            return m
    return None


def send_telegram(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("[info] Telegram nie skonfigurowany, pomijam wyslanie")
        return
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=15,
        )
        if r.status_code != 200:
            print(f"[warn] telegram HTTP {r.status_code}: {r.text}")
    except Exception as e:
        print(f"[warn] telegram send failed: {e}")


def chunk_lines(lines, max_len):
    chunks, current = [], ""
    for line in lines:
        if len(current) + len(line) + 1 > max_len:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current:
        chunks.append(current)
    return chunks


def main():
    deals = find_cheap_flights()
    print(f"Znaleziono {len(deals)} kandydatow ponizej progu cenowego")
    if not deals:
        return

    teams = build_team_id_lookup()
    team_id_cache = {}
    # jedno zapytanie o mecze domowe na cale okno wyszukiwania, per unikalny klub
    # (tylko dla miast, dla ktorych faktycznie znaleziono tania oferte)
    search_from = min(d["out_date"] for d in deals)
    search_to = max(d["ret_date"] for d in deals)
    home_matches_cache = {}
    for d in deals:
        for club in d["clubs"]:
            if club in home_matches_cache:
                continue
            if club not in team_id_cache:
                team_id_cache[club] = find_team_id(club, teams)
            team_id = team_id_cache[club]
            home_matches_cache[club] = (
                fetch_home_matches(team_id, search_from, search_to) if team_id else []
            )

    # pokazujemy TYLKO oferty, gdzie w trakcie pobytu jest mecz domowy (w bezpiecznym
    # oknie - nie w dniu przylotu/wylotu), zeby wiadomosc byla krotka i na temat
    final_deals = []
    for d in deals:
        for club in d["clubs"]:
            match = match_in_range(home_matches_cache.get(club, []), d["out_date"], d["ret_date"])
            if match:
                d["match_club"] = club
                d["match"] = match
                final_deals.append(d)
                break

    print(f"Z tego {len(final_deals)} pokrywa sie z meczem domowym w bezpiecznym terminie")
    if not final_deals:
        return

    lines = [
        "🏖 <b>Tanie city breaki z Krakowa (2 noce) + mecz</b>",
        "💶 Ceny to loty w obie strony\n",
    ]

    deals_by_city = {}
    for d in final_deals:
        deals_by_city.setdefault(d["city"], []).append(d)
    # miasta posortowane po najtanszej ofercie w danym miescie
    sorted_cities = sorted(deals_by_city.items(), key=lambda kv: min(x["price"] for x in kv[1]))

    for city, city_deals in sorted_cities:
        iata = city_deals[0]["iata"]
        lines.append(f"✈️ <b>{city} ({iata})</b>")
        for d in sorted(city_deals, key=lambda x: x["price"]):
            match = d["match"]
            opponent = match["awayTeam"]["name"]
            match_date = date.fromisoformat(match["utcDate"][:10])
            lines.append(
                f"   💰 {d['price']:.0f} PLN | 📅 {d['out_date']:%d.%m} → {d['ret_date']:%d.%m}\n"
                f"   ⚽ {d['match_club']} vs {opponent} ({match_date:%d.%m})"
            )
        lines.append("")  # odstep miedzy miastami

    for chunk in chunk_lines(lines, TELEGRAM_MAX_LEN):
        send_telegram(chunk)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[error] {e}")
        sys.exit(0)  # nie failuj workflow - po prostu brak wyniku w tym uruchomieniu
