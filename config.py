"""Konfiguracja: skad lecimy, na ile nocy, i jakie miasta/progi cenowe/kluby sprawdzamy.

Ceny to punkty startowe (szacunki na podstawie typowych stawek Ryanair z Krakowa) -
dostosuj je po pierwszych uruchomieniach, gdy zobaczysz realne wyniki.
"""

ORIGIN = "KRK"          # Krakow-Balice
STAY_NIGHTS = 2         # dlugosc pobytu w docelowym miescie
MONTHS_AHEAD = 3        # ile miesiecy naprzod szukac

# Dni tygodnia wylotu ktore bierzemy pod uwage (date.weekday(): pon=0 ... niedz=6).
# Poniedzialek celowo wylaczony: przy STAY_NIGHTS=2 dawalby powrot w srode,
# a powrot ma wypadac najpozniej we wtorek.
ALLOWED_OUT_WEEKDAYS = {4, 5, 6}  # piatek, sobota, niedziela

# Bufory czasowe (w godzinach) przy sprawdzaniu czy da sie zdazyc na mecz w dniu
# przylotu/wylotu - to szacunki (dojazd na stadion / powrot na lotnisko), nie gwarancja.
ARRIVAL_BUFFER_HOURS = 3    # ile godzin po przylocie potrzeba, zeby zdazyc na poczatek meczu
DEPARTURE_BUFFER_HOURS = 5  # ile godzin przed wylotem musi zaczac sie mecz (kickoff + ~2h meczu + dojazd)

# iata: kod lotniska docelowego uzywany przez Ryanair (czasem to lotnisko "regionalne",
# np. Bergamo dla Mediolanu, Beauvais dla Paryza - tak lata Ryanair).
# tz: strefa czasowa lotniska docelowego (IANA), potrzebna do porownania godziny lotu
# z godzina meczu w dniu przylotu/wylotu.
# clubs: nazwy klubow do dopasowania w football-data.org (dopasowanie jest "fuzzy" -
# wystarczy czesc nazwy, patrz find_deals.py:find_team_id).
DESTINATIONS = [
    {"name": "Porto", "iata": "OPO", "tz": "Europe/Lisbon", "max_price_pln": 350, "clubs": ["Porto"]},
    {"name": "Mediolan", "iata": "BGY", "tz": "Europe/Rome", "max_price_pln": 170, "clubs": ["Inter", "Milan"]},
    {"name": "Londyn", "iata": "STN", "tz": "Europe/London", "max_price_pln": 200,
     "clubs": ["Arsenal", "Chelsea", "Tottenham", "West Ham", "Fulham", "Crystal Palace"]},
    {"name": "Madryt", "iata": "MAD", "tz": "Europe/Madrid", "max_price_pln": 250, "clubs": ["Real Madrid"]},
    {"name": "Barcelona", "iata": "BCN", "tz": "Europe/Madrid", "max_price_pln": 250, "clubs": ["Barcelona"]},
    {"name": "Rzym", "iata": "CIA", "tz": "Europe/Rome", "max_price_pln": 180, "clubs": ["Roma"]},
    # Ryanair lata do Monachium z lotniska Memmingen (FMM), nie z glownego MUC.
    {"name": "Monachium", "iata": "FMM", "tz": "Europe/Berlin", "max_price_pln": 180, "clubs": ["Bayern"]},
    {"name": "Dortmund", "iata": "DTM", "tz": "Europe/Berlin", "max_price_pln": 150, "clubs": ["Dortmund"]},
    {"name": "Liverpool", "iata": "LPL", "tz": "Europe/London", "max_price_pln": 250, "clubs": ["Liverpool"]},
    {"name": "Manchester", "iata": "MAN", "tz": "Europe/London", "max_price_pln": 250,
     "clubs": ["Manchester United", "Manchester City"]},
    {"name": "Rennes", "iata": "RNS", "tz": "Europe/Paris", "max_price_pln": 220, "clubs": ["Rennes"]},
]

# Kompetycje football-data.org przeszukiwane przy budowaniu mapy nazwa->id klubu
# (darmowy plan zwykle obejmuje te najwazniejsze; PPL - Portugalia - bywa ograniczona,
# skrypt po prostu pominie kluby ktorych nie znajdzie).
FOOTBALL_COMPETITIONS = ["PL", "PD", "SA", "BL1", "FL1", "DED", "PPL"]

# Osobny profil zimowy: cena za osobe za loty w obie strony, bez noclegu.
SUNNY_STAY_NIGHTS = (2, 3)
SUNNY_MAX_PRICE_PLN = 220
SUNNY_DESTINATIONS = [
    {"name": "Malaga", "iata": "AGP", "tz": "Europe/Madrid"},
    {"name": "Teneryfa", "iata": "TFS", "tz": "Atlantic/Canary"},
    {"name": "Gran Canaria", "iata": "LPA", "tz": "Atlantic/Canary"},
    {"name": "Lanzarote", "iata": "ACE", "tz": "Atlantic/Canary"},
    {"name": "Fuerteventura", "iata": "FUE", "tz": "Atlantic/Canary"},
    {"name": "Rzym", "iata": "CIA", "tz": "Europe/Rome"},
    {"name": "Rzym", "iata": "FCO", "tz": "Europe/Rome"},
    {"name": "Bari", "iata": "BRI", "tz": "Europe/Rome"},
    {"name": "Malta", "iata": "MLA", "tz": "Europe/Malta"},
    {"name": "Alicante", "iata": "ALC", "tz": "Europe/Madrid"},
    {"name": "Katania", "iata": "CTA", "tz": "Europe/Rome"},
    {"name": "Barcelona", "iata": "BCN", "tz": "Europe/Madrid"},
    {"name": "Neapol", "iata": "NAP", "tz": "Europe/Rome"},
    {"name": "Pafos", "iata": "PFO", "tz": "Asia/Nicosia"},
]
