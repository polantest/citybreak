import unittest
from datetime import date
from unittest.mock import patch

import find_deals


class FixedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 5)


class SunnyDealsTests(unittest.TestCase):
    def test_season_uses_current_or_next_year(self):
        self.assertEqual(find_deals.sunny_months(date(2027, 2, 1))[0], date(2027, 1, 1))
        self.assertEqual(find_deals.sunny_months(date(2027, 3, 1))[0], date(2028, 1, 1))

    @patch.object(find_deals, "date", FixedDate)
    @patch.object(find_deals, "SUNNY_DESTINATIONS", [{"name": "Malaga", "iata": "AGP", "tz": "Europe/Madrid"}])
    @patch.object(find_deals, "fetch_return_price_map")
    @patch.object(find_deals, "fetch_month_fares")
    def test_sunny_deals_include_weekdays_both_stays_and_march_returns(self, fetch_fares, fetch_returns):
        def fares(origin, dest, month, durations):
            self.assertEqual(durations, (2, 3, 4))
            if month.month == 1:
                return [{"day": "2027-01-04", "arrivalDate": "2027-01-05T00:50:00",
                         "price": {"value": 100}}]
            return [{"day": "2027-02-28", "arrivalDate": "2027-02-28T12:00:00",
                     "price": {"value": 120}}]

        fetch_fares.side_effect = fares
        fetch_returns.return_value = {
            "2027-01-07": (100, None),
            "2027-01-08": (100.01, None),
            "2027-03-02": (79, None),
            "2027-03-03": (80, None),
        }

        deals = find_deals.find_cheap_flights(sunny=True)

        self.assertEqual(
            [(d["out_date"].isoformat(), d["ret_date"].isoformat(), d["nights"], d["price"]) for d in deals],
            [("2027-01-04", "2027-01-07", 2, 200),
             ("2027-02-28", "2027-03-02", 2, 199),
             ("2027-02-28", "2027-03-03", 3, 200)],
        )
        self.assertEqual([m.month for m in fetch_returns.call_args.args[1]], [1, 2, 3])

    @patch.object(find_deals, "send_telegram")
    @patch.object(find_deals, "build_team_id_lookup")
    @patch.object(find_deals, "find_cheap_flights")
    def test_sunny_output_does_not_require_football(self, find_flights, teams, send):
        find_flights.return_value = [{
            "city": "Malaga", "iata": "AGP", "price": 199.99,
            "out_date": date(2027, 1, 4), "ret_date": date(2027, 1, 7), "nights": 3,
        }]
        find_deals.main(sunny=True)
        teams.assert_not_called()
        self.assertIn("199.99 PLN", send.call_args.args[0])
        self.assertIn("3 noce", send.call_args.args[0])
        self.assertNotIn("⚽", send.call_args.args[0])

    @patch.object(find_deals, "month_starts", return_value=[date(2027, 1, 1)])
    @patch.object(find_deals, "DESTINATIONS", [
        {"name": "Rzym", "iata": "CIA", "tz": "Europe/Rome", "max_price_pln": 180, "clubs": ["Roma"]}
    ])
    @patch.object(find_deals, "fetch_return_price_map")
    @patch.object(find_deals, "fetch_month_fares")
    def test_existing_profile_keeps_weekday_night_and_price_filters(
        self, fetch_fares, fetch_returns, month_starts
    ):
        fetch_fares.return_value = [
            {"day": "2027-01-01", "price": {"value": 90}},
            {"day": "2027-01-04", "price": {"value": 50}},
        ]
        fetch_returns.return_value = {
            "2027-01-03": (90, None),
            "2027-01-06": (50, None),
        }
        deals = find_deals.find_cheap_flights()
        self.assertEqual([(d["out_date"], d["ret_date"], d["price"]) for d in deals],
                         [(date(2027, 1, 1), date(2027, 1, 3), 180)])
        self.assertEqual(fetch_fares.call_args.args[3], (2,))


if __name__ == "__main__":
    unittest.main()
