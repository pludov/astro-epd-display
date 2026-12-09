import asyncio
import contextlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import scrape


class BatteryStatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)

    def supply(self, name, **values):
        directory = self.root / name
        directory.mkdir()
        for key, value in values.items():
            (directory / key).write_text(str(value))

    def test_missing_and_zero_capacity(self):
        self.assertIsNone(scrape.get_battery_status(self.root))
        self.supply("BAT0", capacity=0)
        self.assertEqual(scrape.get_battery_status(self.root), {
            "capacity": 0, "online": None,
        })

    def test_online_status_and_battery_selection(self):
        self.supply("BAT1", capacity=90)
        self.supply("BAT0", capacity=25)
        self.supply("AC0", online=0)
        self.supply("USB0", online=1)
        self.assertEqual(scrape.get_battery_status(self.root), {
            "capacity": 25, "online": True,
        })
        (self.root / "USB0" / "online").write_text("0")
        self.assertEqual(scrape.get_battery_status(self.root)["online"], False)

    def test_mains_without_battery(self):
        self.supply("AC0", online=1)
        self.assertEqual(scrape.get_battery_status(self.root), {
            "capacity": None, "online": True,
        })
        (self.root / "AC0" / "online").write_text("0")
        self.assertEqual(scrape.get_battery_status(self.root), {
            "capacity": None, "online": False,
        })
        (self.root / "AC0" / "online").unlink()
        self.assertIsNone(scrape.get_battery_status(self.root))

    def test_invalid_capacity_does_not_hide_mains(self):
        self.supply("BAT0", capacity="invalid")
        self.supply("AC0", online=0)
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            status = scrape.get_battery_status(self.root)
        self.assertEqual(status, {"capacity": None, "online": False})
        self.assertIn("BAT0/capacity", errors.getvalue())

    def test_invalid_values_are_reported_and_not_used(self):
        self.supply("BAT0", capacity=101)
        self.supply("BAT1", capacity=50)
        self.supply("AC0", online="invalid")
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            status = scrape.get_battery_status(self.root)
        self.assertEqual(status, {"capacity": 50, "online": None})
        self.assertIn("BAT0/capacity", errors.getvalue())
        self.assertIn("AC0/online", errors.getvalue())

    def test_monitor_emits_only_changes_including_removal(self):
        values = [
            {"capacity": 25, "online": False},
            {"capacity": 25, "online": False},
            {"capacity": 25, "online": True},
            {"capacity": None, "online": True},
            {"capacity": None, "online": False},
            None,
        ]

        async def stop_after_values(_):
            if not values:
                raise asyncio.CancelledError

        with mock.patch.object(scrape, "get_battery_status", side_effect=lambda: values.pop(0)):
            with mock.patch.object(scrape.asyncio, "sleep", side_effect=stop_after_values):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    with self.assertRaises(asyncio.CancelledError):
                        asyncio.run(scrape.battery_monitor())
        self.assertEqual([json.loads(line) for line in output.getvalue().splitlines()], [
            {"battery": {"capacity": 25, "online": False}},
            {"battery": {"capacity": 25, "online": True}},
            {"battery": {"capacity": None, "online": True}},
            {"battery": {"capacity": None, "online": False}},
            {"battery": None},
        ])


if __name__ == "__main__":
    unittest.main()
