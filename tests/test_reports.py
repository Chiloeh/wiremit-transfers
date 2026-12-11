import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import ROOT, connect, initialize


class ReportTests(unittest.TestCase):
    def test_reports_respect_status_time_customer_and_numeric_sort(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ, DATABASE_PATH=str(Path(directory) / "reports.sqlite3")
        ):
            initialize()
            with connect() as db:
                db.execute("DELETE FROM transfers")
                # Same customer has a prior-month payment and a failed attempt.
                db.executescript("""
                    INSERT INTO transfers VALUES
                    (1,1,1,5000,200,5200,'PAID',datetime('now','start of month')),
                    (2,2,3,10000,300,10300,'PAID',datetime('now','start of month')),
                    (3,1,1,5000,200,5200,'PAID',datetime('now','start of month','-1 second')),
                    (4,1,1,5000,200,5200,'PENDING',datetime('now','-61 minutes')),
                    (5,1,1,5000,200,5200,'PENDING',datetime('now','-59 minutes')),
                    (6,1,1,5000,200,5200,'FAILED',datetime('now'));
                """)
                old, totals, never = [
                    [tuple(row) for row in db.execute(sql)]
                    for sql in (ROOT / "queries.sql").read_text().split(";") if sql.strip()
                ]
            self.assertEqual([row[:3] for row in old], [(4, "Tari Demo", "Rudo Demo")])
            self.assertEqual(totals, [(2, "Lebo Demo", "100.00", "3.00"),
                                      (1, "Tari Demo", "50.00", "2.00"),
                                      (3, "Kuda Demo", "0.00", "0.00")])
            self.assertEqual(never, [(3, "Kuda Demo")])
