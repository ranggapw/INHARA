import os
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import app
from streamlit.testing.v1 import AppTest


class AppDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.previous_db_path = app.DB_PATH
        app.DB_PATH = Path(self.temporary_directory.name) / "test.db"
        app.init_db()
        self.kepala = app.create_user(
            "kepala01", "password-kepala", "Kepala Uji", role="kepala"
        )
        self.petugas = app.create_user(
            "petugas01",
            "password-petugas",
            "Petugas Uji",
            role="petugas",
            actor=self.kepala,
        )
        self.owner = app.create_user(
            "owner01",
            "password-owner",
            "Owner Uji",
            role="owner",
            actor=self.kepala,
        )
        with app.connect_db() as connection:
            self.equipment_id = connection.execute(
                "SELECT id FROM equipment LIMIT 1"
            ).fetchone()["id"]

    def tearDown(self) -> None:
        app.DB_PATH = self.previous_db_path
        self.temporary_directory.cleanup()

    def test_role_pages_and_backend_guard_match_documented_roles(self) -> None:
        self.assertEqual(
            app.ROLE_LABELS,
            {"kepala": "Kepala", "petugas": "Petugas", "owner": "Owner"},
        )
        self.assertIn("Pengguna & audit", app.ROLE_PAGES["kepala"])
        self.assertNotIn("Inventaris", app.ROLE_PAGES["owner"])
        with self.assertRaises(PermissionError):
            app.require_role(self.owner, "kepala")
        with self.assertRaises(PermissionError):
            app.create_user(
                "blocked01",
                "password-123",
                role="petugas",
                actor=self.owner,
            )
        with self.assertRaises(PermissionError):
            app.record_stock_receipt(
                self.equipment_id,
                1,
                date.today(),
                "",
                self.owner,
            )
        with self.assertRaises(PermissionError):
            app.update_user_role(
                int(self.petugas["id"]), "owner", self.owner
            )
        self.assertEqual(app.load_login_history(self.petugas), [])
        with self.assertRaises(PermissionError):
            app.load_login_history(self.owner)

    def test_first_account_is_head_and_public_signup_then_closes(self) -> None:
        registration_path = Path(self.temporary_directory.name) / "registration.db"
        previous_db_path = app.DB_PATH
        try:
            app.DB_PATH = registration_path
            app.init_db()
            first_user = app.create_user(
                "firsthead", "password-first", role="kepala"
            )
            self.assertEqual(first_user["role"], "kepala")
            with self.assertRaises(PermissionError):
                app.create_user(
                    "openuser", "password-open", role="petugas"
                )
        finally:
            app.DB_PATH = previous_db_path

    def test_legacy_roles_migrate_to_current_roles(self) -> None:
        legacy_path = Path(self.temporary_directory.name) / "legacy.db"
        with sqlite3.connect(legacy_path) as connection:
            connection.executescript(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL DEFAULT '',
                    role TEXT NOT NULL DEFAULT 'kasir'
                        CHECK (role IN ('owner', 'admin', 'kasir', 'staf')),
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    last_login_at TEXT
                );
                CREATE TABLE login_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                    username_attempted TEXT NOT NULL,
                    action TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    ip_address TEXT NOT NULL DEFAULT '',
                    user_agent TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                INSERT INTO users
                    (username, password_hash, role, created_at)
                VALUES
                    ('oldadmin', 'hash', 'admin', '2026-01-01'),
                    ('oldcashier', 'hash', 'kasir', '2026-01-01'),
                    ('oldowner', 'hash', 'owner', '2026-01-01');
                """
            )
        app.DB_PATH = legacy_path
        app.init_db()
        with app.connect_db() as connection:
            roles = {
                row["username"]: row["role"]
                for row in connection.execute(
                    "SELECT username, role FROM users"
                )
            }
        self.assertEqual(
            roles,
            {
                "oldadmin": "kepala",
                "oldcashier": "petugas",
                "oldowner": "owner",
            },
        )
        with app.connect_db() as connection:
            self.assertEqual(
                connection.execute("PRAGMA foreign_key_check").fetchall(),
                [],
            )

    def test_stock_receipt_updates_units_and_audit(self) -> None:
        receipt_code = app.record_stock_receipt(
            self.equipment_id, 2, date.today(), "uji penerimaan", self.petugas
        )
        with app.connect_db() as connection:
            stock = connection.execute(
                "SELECT stock FROM equipment WHERE id = ?",
                (self.equipment_id,),
            ).fetchone()["stock"]
            receipt_count = connection.execute(
                "SELECT COUNT(*) FROM stock_receipt_details"
            ).fetchone()[0]
            audit_count = connection.execute(
                "SELECT COUNT(*) FROM audit_log WHERE entity_id = ?",
                (receipt_code,),
            ).fetchone()[0]
        self.assertEqual(stock, 6)
        self.assertEqual(receipt_count, 1)
        self.assertEqual(audit_count, 1)

    def test_cancellation_requires_head_reason_and_future_rental(self) -> None:
        tomorrow = date.today() + timedelta(days=1)
        code = app.save_rental(
            "Penyewa Uji",
            "Alamat Simulasi",
            "081234567890",
            tomorrow,
            tomorrow + timedelta(days=2),
            {self.equipment_id: 1},
            self.petugas,
        )
        with app.connect_db() as connection:
            transaction = connection.execute(
                "SELECT id FROM rental_transactions WHERE code = ?", (code,)
            ).fetchone()
            transaction_id = transaction["id"]
        with self.assertRaises(ValueError):
            app.cancel_transaction(transaction_id, " ", self.kepala)
        with self.assertRaises(PermissionError):
            app.cancel_transaction(transaction_id, "alasan", self.petugas)
        app.cancel_transaction(transaction_id, "Jadwal berubah", self.kepala)
        with app.connect_db() as connection:
            transaction = connection.execute(
                "SELECT status, cancelled_by, cancellation_note "
                "FROM rental_transactions WHERE id = ?",
                (transaction_id,),
            ).fetchone()
            allocations = connection.execute(
                "SELECT COUNT(*) FROM rental_unit_details WHERE transaction_id = ?",
                (transaction_id,),
            ).fetchone()[0]
        self.assertEqual(transaction["status"], "Dibatalkan")
        self.assertEqual(transaction["cancelled_by"], "kepala01")
        self.assertEqual(transaction["cancellation_note"], "Jadwal berubah")
        self.assertEqual(allocations, 0)

    def test_payment_and_return_are_recorded(self) -> None:
        code = app.save_rental(
            "Penyewa Uji",
            "Alamat Simulasi",
            "081234567891",
            date.today(),
            date.today() + timedelta(days=2),
            {self.equipment_id: 1},
            self.petugas,
        )
        with app.connect_db() as connection:
            transaction = connection.execute(
                "SELECT * FROM rental_transactions WHERE code = ?", (code,)
            ).fetchone()
        app.record_rental_payment(
            transaction["id"],
            "Pembayaran",
            10000,
            date.today(),
            "Tunai",
            "Pembayaran awal",
            self.petugas,
        )
        app.return_transaction(transaction, date.today(), self.petugas)
        with app.connect_db() as connection:
            payment_count = connection.execute(
                "SELECT COUNT(*) FROM rental_payments WHERE transaction_id = ?",
                (transaction["id"],),
            ).fetchone()[0]
            return_count = connection.execute(
                "SELECT COUNT(*) FROM rental_unit_returns WHERE transaction_id = ?",
                (transaction["id"],),
            ).fetchone()[0]
            status = connection.execute(
                "SELECT status FROM rental_transactions WHERE id = ?",
                (transaction["id"],),
            ).fetchone()["status"]
        self.assertEqual(payment_count, 1)
        self.assertEqual(return_count, 1)
        self.assertEqual(status, "Selesai")

    def test_role_pages_render_and_expose_only_allowed_navigation(self) -> None:
        expected_pages = {
            "kepala": (
                "Ringkasan",
                "Inventaris",
                "Identitas penyewa",
                "Transaksi",
                "Pengembalian",
                "Laporan",
                "Pengguna & audit",
            ),
            "petugas": (
                "Ringkasan",
                "Inventaris",
                "Transaksi",
                "Pengembalian",
                "Laporan",
            ),
            "owner": ("Dasbor Owner",),
        }
        with patch.dict(os.environ, {"INHARA_DB_PATH": str(app.DB_PATH)}):
            for role, user in (
                ("kepala", self.kepala),
                ("petugas", self.petugas),
                ("owner", self.owner),
            ):
                for page in expected_pages[role]:
                    test = AppTest.from_file(
                        str(Path(app.__file__)), default_timeout=20
                    )
                    test.session_state["auth_user"] = user
                    test.session_state["main_menu"] = page
                    test.run()
                    self.assertEqual(
                        [item.value for item in test.exception],
                        [],
                        f"{role} page {page} raised a Streamlit exception",
                    )
                    button_labels = {button.label for button in test.button}
                    self.assertTrue(
                        set(expected_pages[role]).issubset(button_labels)
                    )
                    forbidden = (
                        {"Pengguna & audit", "Identitas penyewa"}
                        if role == "petugas"
                        else {"Inventaris", "Pengguna & audit"}
                        if role == "owner"
                        else set()
                    )
                    self.assertTrue(forbidden.isdisjoint(button_labels))


if __name__ == "__main__":
    unittest.main()
