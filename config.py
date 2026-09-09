"""Konfiguracja: skad lecimy, na ile nocy, i jakie miasta/progi cenowe/kluby sprawdzamy.

Ceny to punkty startowe (szacunki na podstawie typowych stawek Ryanair z Krakowa) -
dostosuj je po pierwszych uruchomieniach, gdy zobaczysz realne wyniki.
"""

ORIGIN = "KRK"          # Krakow-Balice
STAY_NIGHTS = 2         # dlugosc pobytu w docelowym miescie
MONTHS_AHEAD = 3        # ile miesiecy naprzod szukac

# Dni tygodnia wylotu ktore bierzemy pod uwage (date.weekday(): pon=0 ... niedz=6).
# Domyslnie tylko wyloty pt/sob/niedz/pon (typowy city-break weekendowy).
ALLOWED_OUT_WEEKDAYS = {4, 5, 6, 0}  # piatek, sobota, niedziela, poniedzialek

# iata: kod lotniska docelowego uzywany przez Ryanair (czasem to lotnisko "regionalne",
# np. Bergamo dla Mediolanu, Beauvais dla Paryza - tak lata Ryanair).
# clubs: nazwy klubow do dopasowania w football-data.org (dopasowanie jest "fuzzy" -
# wystarczy czesc nazwy, patrz find_deals.py:find_team_id).
DESTINATIONS = [
    {"name": "Porto", "iata": "OPO", "max_price_pln": 300, "clubs": ["Porto"]},
    {"name": "Mediolan", "iata": "BGY", "max_price_pln": 200, "clubs": ["Inter", "Milan"]},
    {"name": "Londyn", "iata": "STN", "max_price_pln": 250,
     "clubs": ["Arsenal", "Chelsea", "Tottenham", "West Ham", "Fulham", "Crystal Palace"]},
    {"name": "Madryt", "iata": "MAD", "max_price_pln": 350, "clubs": ["Real Madrid", "Atletico"]},
    {"name": "Barcelona", "iata": "BCN", "max_price_pln": 300, "clubs": ["Barcelona", "Espanyol"]},
    {"name": "Rzym", "iata": "CIA", "max_price_pln": 250, "clubs": ["Roma", "Lazio"]},
    {"name": "Neapol", "iata": "NAP", "max_price_pln": 300, "clubs": ["Napoli"]},
    {"name": "Lizbona", "iata": "LIS", "max_price_pln": 350, "clubs": ["Benfica", "Sporting"]},
    {"name": "Paryz", "iata": "BVA", "max_price_pln": 300, "clubs": ["Paris"]},
    {"name": "Dublin", "iata": "DUB", "max_price_pln": 350, "clubs": []},
    {"name": "Berlin", "iata": "BER", "max_price_pln": 200, "clubs": ["Union Berlin", "Hertha"]},
    {"name": "Ateny", "iata": "ATH", "max_price_pln": 400, "clubs": ["Olympiacos", "Panathinaikos", "AEK"]},
    {"name": "Turyn", "iata": "TRN", "max_price_pln": 300, "clubs": ["Juventus", "Torino"]},
    # Ryanair lata do Monachium z lotniska Memmingen (FMM), nie z glownego MUC.
    {"name": "Monachium", "iata": "FMM", "max_price_pln": 250, "clubs": ["Bayern"]},
    {"name": "Dortmund", "iata": "DTM", "max_price_pln": 200, "clubs": ["Dortmund"]},
    {"name": "Liverpool", "iata": "LPL", "max_price_pln": 300, "clubs": ["Liverpool", "Everton"]},
    {"name": "Manchester", "iata": "MAN", "max_price_pln": 300, "clubs": ["Manchester United", "Manchester City"]},
    {"name": "Rennes", "iata": "RNS", "max_price_pln": 300, "clubs": ["Rennes"]},
]

# Kompetycje football-data.org przeszukiwane przy budowaniu mapy nazwa->id klubu
# (darmowy plan zwykle obejmuje te najwazniejsze; PPL - Portugalia - bywa ograniczona,
# skrypt po prostu pominie kluby ktorych nie znajdzie).
FOOTBALL_COMPETITIONS = ["PL", "PD", "SA", "BL1", "FL1", "DED", "PPL"]
