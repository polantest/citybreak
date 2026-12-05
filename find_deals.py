"""Szuka tanich lotow city-break z Krakowa, opcjonalnie z meczem.

Zrodla danych:
- Ryanair farfnd v4 API (publiczne, bez klucza) - ceny lotow.
- football-data.org v4 API (darmowy klucz) - mecze domowe.
- Telegram Bot API - powiadomienia.
"""

import argparse
import os
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

from config import (
    DESTINATIONS,
    ORIGIN,
    STAY_NIGHTS,
    MONTHS_AHEAD,
    ALLOWED_OUT_WEEKDAYS,
    ARRIVAL_BUFFER_HOURS,
    DEPARTURE_BUFFER_HOURS,
    FOOTBALL_COMPETITIONS,
    SUNNY_DESTINATIONS,
    SUNNY_MAX_PRICE_PLN,
    SUNNY_STAY_NIGHTS,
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


def fetch_month_fares(origin, dest, month_start, nights=(STAY_NIGHTS,)):
    url = RYANAIR_URL.format(origin=origin, dest=dest)
    params = {
        "outboundMonthOfDate": month_start.isoformat(),
        "currency": "PLN",
        "durationFrom": min(nights),
        "durationTo": max(nights),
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


def fetch_return_price_map(dest_code, months, nights=(STAY_NIGHTS,)):
    """Cena Ryanaira w cheapestPerDay to TYLKO lot w jedna strone (zweryfikowane: identyczna
    cena niezaleznie od durationFrom/To). Zeby dostac prawdziwa cene w obie strony trzeba
    osobno pobrac loty powrotne (dest->ORIGIN) i zsumowac je z lotem w tam.
    Zwraca mape dzien -> (cena, godzina wylotu lokalna na lotnisku docelowym)."""
    price_map = {}
    for month_start in months:
        for fare in fetch_month_fares(dest_code, ORIGIN, month_start, nights):
            if fare.get("soldOut") or fare.get("unavailable"):
                continue
            departure = datetime.fromisoformat(fare["departureDate"]) if fare.get("departureDate") else None
            price_map[fare["day"]] = (fare["price"]["value"], departure)
    return price_map


def sunny_months(today):
    """Najblizszy sezon styczen-luty, wraz z marcem na loty powrotne."""
    year = today.year if today.month <= 2 else today.year + 1
    return [date(year, month, 1) for month in (1, 2, 3)]


def find_cheap_flights(sunny=False):
    deals = []
    # +1 miesiac zapasu, bo data powrotu moze wypasc juz w kolejnym miesiacu
    months = sunny_months(date.today()) if sunny else month_starts(MONTHS_AHEAD + 1)
    outbound_months = months[:2] if sunny else months[:MONTHS_AHEAD]
    nights = SUNNY_STAY_NIGHTS if sunny else (STAY_NIGHTS,)
    # Przylot po polnocy moze przesunac powrot o dodatkowy dzien wzgledem wylotu.
    fare_durations = (*nights, max(nights) + 1) if sunny else nights
    for dest in SUNNY_DESTINATIONS if sunny else DESTINATIONS:
        code = dest["iata"]
        print(f"Sprawdzam {dest['name']} ({code})...")
        return_data = fetch_return_price_map(code, months, fare_durations)
        for month_start in outbound_months:
            fares = fetch_month_fares(ORIGIN, code, month_start, fare_durations)
            for fare in fares:
                if fare.get("soldOut") or fare.get("unavailable"):
                    continue
                out_date = date.fromisoformat(fare["day"])
                if sunny and out_date < date.today():
                    continue
                if not sunny and out_date.weekday() not in ALLOWED_OUT_WEEKDAYS:
                    continue
                out_arrival = (
                    datetime.fromisoformat(fare["arrivalDate"]) if fare.get("arrivalDate") else None
                )
                if sunny and out_arrival is None:
                    print(f"  [warn] {code} {out_date}: brak daty przylotu, pomijam")
                    continue
                stay_start = out_arrival.date() if sunny else out_date
                for stay_nights in nights:
                    ret_date = stay_start + timedelta(days=stay_nights)
                    return_info = return_data.get(ret_date.isoformat())
                    if return_info is None:
                        continue
                    return_price, ret_departure = return_info
                    total_price = fare["price"]["value"] + return_price
                    max_price = SUNNY_MAX_PRICE_PLN if sunny else dest["max_price_pln"]
                    if total_price <= max_price:
                        deals.append({
                            "city": dest["name"],
                            "iata": code,
                            "tz": dest["tz"],
                            "price": total_price,
                            "out_date": out_date,
                            "ret_date": ret_date,
                            "nights": stay_nights,
                            "out_arrival": out_arrival,
                            "ret_departure": ret_departure,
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


def match_allowed(match, deal):
    """Sprawdza czy da sie zdazyc na mecz: w pelnym dniu pobytu zawsze tak, a w dniu
    przylotu/wylotu tylko jesli godziny lotu i meczu (po konwersji do lokalnej strefy
    czasowej miasta docelowego) dają rozsadny bufor czasowy - patrz config.py."""
    match_utc = datetime.fromisoformat(match["utcDate"].replace("Z", "+00:00"))
    match_local = match_utc.astimezone(ZoneInfo(deal["tz"])).replace(tzinfo=None)
    match_date = match_local.date()
    out_date, ret_date = deal["out_date"], deal["ret_date"]

    if out_date < match_date < ret_date:
        return True
    if match_date == out_date and deal["out_arrival"] is not None:
        return match_local >= deal["out_arrival"] + timedelta(hours=ARRIVAL_BUFFER_HOURS)
    if match_date == ret_date and deal["ret_departure"] is not None:
        return match_local + timedelta(hours=DEPARTURE_BUFFER_HOURS) <= deal["ret_departure"]
    return False


def find_match_for_deal(matches, deal):
    for m in matches:
        if match_allowed(m, deal):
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


def main(sunny=False):
    deals = find_cheap_flights(sunny)
    print(f"Znaleziono {len(deals)} kandydatow ponizej progu cenowego")
    if not deals:
        return

    if sunny:
        final_deals = deals
    else:
        final_deals = filter_match_deals(deals)
        if not final_deals:
            return

    lines = [
        ("🏖 <b>Zimowe city breaki z Krakowa (2–3 noce)</b>"
         if sunny else "🏖 <b>Tanie city breaki z Krakowa (2 noce) + mecz</b>"),
        "💶 Ceny za osobe: loty w obie strony, bez noclegu\n",
    ]
    if sunny:
        print("Zimowe city breaki: cena za osobe, loty w obie strony, bez noclegu")

    deals_by_city = {}
    for d in final_deals:
        deals_by_city.setdefault((d["city"], d["iata"]), []).append(d)
    sorted_cities = sorted(deals_by_city.items(), key=lambda kv: min(x["price"] for x in kv[1]))

    for (city, iata), city_deals in sorted_cities:
        lines.append(f"✈️ <b>{city} ({iata})</b>")
        for d in sorted(city_deals, key=lambda x: x["price"]):
            line = (
                f"   💰 {d['price']:.2f} PLN | 📅 {d['out_date']:%d.%m.%Y} → "
                f"{d['ret_date']:%d.%m.%Y}"
            )
            if sunny:
                line += f" | {d['nights']} noce"
                print(
                    f"{city} ({iata}): {d['price']:.2f} PLN | "
                    f"{d['out_date']:%d.%m.%Y} - {d['ret_date']:%d.%m.%Y} | {d['nights']} noce"
                )
            else:
                match = d["match"]
                opponent = match["awayTeam"]["name"]
                match_utc = datetime.fromisoformat(match["utcDate"].replace("Z", "+00:00"))
                match_local = match_utc.astimezone(ZoneInfo(d["tz"]))
                line += f"\n   ⚽ {d['match_club']} vs {opponent} ({match_local:%d.%m %H:%M})"
            lines.append(line)
        lines.append("")

    for chunk in chunk_lines(lines, TELEGRAM_MAX_LEN):
        send_telegram(chunk)


def filter_match_deals(deals):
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

    # pokazujemy TYLKO oferty, gdzie w trakcie pobytu jest mecz domowy na ktory realnie
    # da sie zdazyc (patrz match_allowed - liczy sie godzina lotu vs godzina meczu)
    final_deals = []
    for d in deals:
        for club in d["clubs"]:
            match = find_match_for_deal(home_matches_cache.get(club, []), d)
            if match:
                d["match_club"] = club
                d["match"] = match
                final_deals.append(d)
                break

    print(f"Z tego {len(final_deals)} pokrywa sie z meczem domowym w bezpiecznym terminie")
    return final_deals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wyszukaj tanie loty city-break.")
    parser.add_argument("--sunny", action="store_true", help="zimowe loty bez warunku meczu")
    args = parser.parse_args()
    try:
        main(sunny=args.sunny)
    except Exception as e:
        print(f"[error] {e}")
        sys.exit(0)  # nie failuj workflow - po prostu brak wyniku w tym uruchomieniu
