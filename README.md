# citybreak

Skrypt szuka lotow Ryanair z Krakowa. Dotychczasowy profil z meczem:

```shell
python find_deals.py
```

Osobny profil zimowy, bez meczu:

```shell
python find_deals.py --sunny
```

Profil zimowy sprawdza wyloty w najblizszym styczniu i lutym, w dowolny
dzien tygodnia, na 2 lub 3 noce. Loty w obie strony kosztuja maksymalnie
200 PLN za osobe; cena nie obejmuje noclegow, bagazu dodatkowego ani innych
uslug. Dostepnosc i ceny moga sie zmienic. Skrypt nie szuka noclegow ani nie
sprawdza pogody. Oferty obejmuja tylko loty znalezione w API Ryanair.
Kierunki i limit mozna zmienic w `config.py`. Lot powrotny moze przypasc
w marcu. Gdy przylot jest po polnocy, noce liczone sa od daty przylotu.

Oba profile uruchamiaja sie codziennie w GitHub Actions i wysylaja
powiadomienia na Telegram, jesli skonfigurowano `TELEGRAM_BOT_TOKEN` i
`TELEGRAM_CHAT_ID`. Profil zimowy wyswietla wyniki rowniez w konsoli i nie
wymaga `FOOTBALL_DATA_TOKEN`.