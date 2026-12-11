import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from database import connect, initialize
from main import app


class TransferApiTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        settings = patch.dict(os.environ, DATABASE_PATH=str(self.path))
        settings.start()
        self.addCleanup(settings.stop)
        initialize()
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.valid = {"customerId": 1, "recipientId": 2, "amount": "100.50"}

    def test_create_read_cancel_then_conflict(self):
        created = self.client.post("/transfers", json=self.valid)
        self.assertEqual(created.status_code, 201)
        data = created.json()
        self.assertEqual([data[k] for k in ("amount", "fee", "total", "status")],
                         ["100.50", "3.02", "103.52", "PENDING"])
        url = f"/transfers/{data['id']}"
        self.assertEqual(self.client.get(url).json(), data)
        self.assertEqual(self.client.patch(url + "/cancel").json()["status"], "CANCELLED")
        self.assertEqual(self.client.get(url).json()["status"], "CANCELLED")
        self.assertEqual(self.client.patch(url + "/cancel").status_code, 409)

    def test_amount_boundaries(self):
        for amount in [10, 1000, 66.67]:
            with self.subTest(amount=amount):
                self.assertEqual(self.client.post("/transfers", json={**self.valid, "amount": amount}).status_code, 201)

    def test_invalid_requests_leave_database_unchanged(self):
        for change in [{"amount": 9.99}, {"amount": 1000.01}, {"amount": "10.001"},
                       {"amount": "NaN"}, {"amount": True}, {"customerId": 99},
                       {"recipientId": 99}, {"recipientId": 3}, {"customerId": True}]:
            with self.subTest(change=change):
                result = self.client.post("/transfers", json={**self.valid, **change})
                self.assertEqual(result.status_code, 400)
                self.assertTrue(result.json()["detail"])
        with connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM transfers").fetchone()[0], 10)

    def test_health_detects_missing_database(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.path.unlink()
        self.assertEqual(self.client.get("/health").status_code, 503)
        self.assertFalse(self.path.exists())

    def test_missing_and_final_transfers(self):
        self.assertEqual(self.client.get("/transfers/99").status_code, 404)
        self.assertEqual(self.client.patch("/transfers/99/cancel").status_code, 404)
        for transfer_id in [3, 5, 6]:
            self.assertEqual(self.client.patch(f"/transfers/{transfer_id}/cancel").status_code, 409)

    def test_list_scope_order_and_filter(self):
        rows = self.client.get("/customers/1/transfers").json()
        self.assertTrue(rows)
        self.assertTrue(all(row["customerId"] == 1 for row in rows))
        order = [(row["createdAt"], row["id"]) for row in rows]
        self.assertEqual(order, sorted(order, reverse=True))
        filtered = self.client.get("/customers/1/transfers?status=PAID").json()
        self.assertEqual(filtered, [row for row in rows if row["status"] == "PAID"])
        self.assertEqual(self.client.get("/customers/3/transfers").json(), [])
        self.assertEqual(self.client.get("/customers/99/transfers").status_code, 404)
        self.assertEqual(self.client.get("/customers/1/transfers?status=BAD").status_code, 400)

    def test_restart_preserves_changes(self):
        self.client.patch("/transfers/1/cancel")
        initialize()
        self.assertEqual(self.client.get("/transfers/1").json()["status"], "CANCELLED")

    def test_database_rejects_mismatched_recipient(self):
        with self.assertRaises(sqlite3.IntegrityError), connect() as db:
            db.execute("UPDATE transfers SET recipient_id = 3 WHERE id = 1")
