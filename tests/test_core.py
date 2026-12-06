import os
import tempfile
import unittest
from unittest.mock import patch

import db_config
import utils


class TestDSAppCore(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.tmp_dir.name, "test_ds_app.db")
        self.db_patch = patch.object(db_config, "DB_FILE", self.test_db)
        self.db_patch.start()
        db_config.init_db()

    def tearDown(self):
        db_config.close_cached_connection()
        self.db_patch.stop()
        self.tmp_dir.cleanup()

    def test_password_hashing_and_legacy_verify(self):
        hashed = utils.hash_password("Secret@123")
        self.assertTrue(utils.is_password_hashed(hashed))
        self.assertTrue(utils.verify_password("Secret@123", hashed))
        self.assertFalse(utils.verify_password("WrongPass", hashed))

        # Legacy plaintext support
        self.assertFalse(utils.is_password_hashed("legacy_plain"))
        self.assertTrue(utils.verify_password("legacy_plain", "legacy_plain"))
        self.assertFalse(utils.verify_password("other", "legacy_plain"))

    def test_stock_validation_and_billing(self):
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P001", "Paracetamol", 25.0, "2027-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P001", 5, 2),
        )

        # Insufficient stock should raise ValueError and not create a bill
        with self.assertRaises(ValueError):
            utils.create_bill(None, [{"product_id": "P001", "quantity": 10, "price": 25.0}])

        self.assertEqual(utils.get_product_stock("P001"), 5)
        self.assertEqual(len(utils.fetch_all("SELECT id FROM bills")), 0)

        # Valid sale should succeed and decrement stock
        bill_id = utils.create_bill(None, [{"product_id": "P001", "quantity": 3, "price": 25.0}])
        self.assertIsNotNone(bill_id)
        self.assertEqual(utils.get_product_stock("P001"), 2)

        # Walk-in bill (customer_id=None) should appear in recent transactions
        recent = utils.get_recent_transactions(5)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["name"], "Walk-in Customer")

        # Update bill beyond available stock (2 + 3 = 5 max) should fail & keep original state
        with self.assertRaises(ValueError):
            utils.update_bill(bill_id, None, [{"product_id": "P001", "quantity": 6, "price": 25.0}])
        self.assertEqual(utils.get_product_stock("P001"), 2)

    def test_search_products_and_sync_inventory(self):
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P002", "Amoxicillin", 50.0, "2028-05-01"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P002", 99, 5),
        )
        sup_id = utils.execute_query("INSERT INTO suppliers (name) VALUES (?)", ("MedSupply",))
        utils.create_purchase(sup_id, [{"product_id": "P002", "quantity": 10, "price": 30.0}])
        utils.create_bill(None, [{"product_id": "P002", "quantity": 4, "price": 50.0}])

        # Sync should reset 99 -> 10 - 4 = 6
        self.assertTrue(utils.sync_all_inventory())
        self.assertEqual(utils.get_product_stock("P002"), 6)

        # search_products should query product_expiry without error
        results = utils.search_products("2028-05")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "P002")

    def test_get_backup_password(self):
        pw = db_config.get_backup_password()
        self.assertIsInstance(pw, str)
        self.assertTrue(len(pw) > 0)

    def test_database_is_encrypted(self):
        with open(self.test_db, "rb") as f:
            header = f.read(16)
        self.assertNotEqual(header, b"SQLite format 3\x00")


if __name__ == "__main__":
    unittest.main()
