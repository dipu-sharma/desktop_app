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

    def test_billing_tax_discount_and_invoice_number(self):
        tax_id = utils.execute_query("INSERT INTO taxes (name, rate) VALUES (?, ?)", ("GST 18%", 18.0))
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, tax_id, product_expiry) VALUES (?, ?, ?, ?, ?)",
            ("P010", "Vitamin C", 100.0, tax_id, "2028-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P010", 20, 5),
        )
        bill_id = utils.create_bill(None, [{"product_id": "P010", "quantity": 2, "price": 100.0}], discount=10.0)
        bill = utils.fetch_one("SELECT * FROM bills WHERE id = ?", (bill_id,))
        self.assertEqual(bill["subtotal_amount"], 200.0)
        self.assertEqual(bill["tax_amount"], 36.0)
        self.assertEqual(bill["discount_amount"], 10.0)
        self.assertEqual(bill["total_amount"], 226.0)
        self.assertTrue(bill["invoice_number"].startswith("INV-"))

        movements = utils.get_stock_movements(10)
        self.assertTrue(any(m["product_id"] == "P010" and m["movement_type"] == "SALE" and m["quantity_delta"] == -2 for m in movements))

    def test_stock_ledger_and_alerts(self):
        from datetime import datetime, timedelta
        soon = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P011", "Expiring Item", 50.0, soon),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P011", 5, 10),
        )
        utils.adjust_stock("P011", 3, 10, "Damaged stock")
        self.assertEqual(utils.get_product_stock("P011"), 3)
        alerts = utils.get_stock_alerts()
        self.assertEqual(alerts["low_stock"], 1)
        self.assertEqual(alerts["expiring_soon"], 1)
        movements = utils.get_stock_movements(5)
        self.assertEqual(movements[0]["movement_type"], "ADJUSTMENT")
        self.assertEqual(movements[0]["quantity_delta"], -2)

    def test_expenses_and_profit_loss(self):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P012", "Syrup", 100.0, "2028-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P012", 10, 2),
        )
        sup_id = utils.execute_query("INSERT INTO suppliers (name) VALUES (?)", ("Alpha Pharma",))
        utils.create_purchase(sup_id, [{"product_id": "P012", "quantity": 5, "price": 40.0}])
        utils.create_bill(None, [{"product_id": "P012", "quantity": 3, "price": 100.0}])
        exp_id = utils.add_expense("Rent", "Shop rent", 50.0, today)

        pl = utils.get_profit_loss_summary(today, today)
        self.assertEqual(pl["total_sales"], 300.0)
        self.assertEqual(pl["total_purchases"], 200.0)
        self.assertEqual(pl["total_expenses"], 50.0)
        self.assertEqual(pl["net_profit"], 50.0)

        utils.delete_expense(exp_id)
        self.assertEqual(len(utils.get_expenses(today, today)), 0)

    def test_gst_invoice_vs_estimate_and_gstr_reports(self):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        tax_id = utils.execute_query("INSERT INTO taxes (name, rate) VALUES (?, ?)", ("GST 18%", 18.0))
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, tax_id, hsn_number, product_expiry) VALUES (?, ?, ?, ?, ?, ?)",
            ("P020", "MedKit", 100.0, tax_id, "3004", "2028-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P020", 10, 2),
        )
        sup_id = utils.execute_query(
            "INSERT INTO suppliers (name, gst_number) VALUES (?, ?)", ("GST Supplier", "27AABCU9603R1ZM")
        )
        cust_id = utils.execute_query(
            "INSERT INTO customers (name, gst_number) VALUES (?, ?)", ("B2B Buyer", "29ABCDE1234F1Z5")
        )

        # 1 GST purchase + 1 Estimate purchase
        p_gst = utils.create_purchase(sup_id, [{"product_id": "P020", "quantity": 1, "price": 100.0}], bill_type="GST_INVOICE")
        p_est = utils.create_purchase(sup_id, [{"product_id": "P020", "quantity": 1, "price": 50.0}], bill_type="ESTIMATE")
        p_gst_row = utils.fetch_one("SELECT * FROM purchases WHERE id = ?", (p_gst,))
        p_est_row = utils.fetch_one("SELECT * FROM purchases WHERE id = ?", (p_est,))
        self.assertEqual(p_gst_row["tax_amount"], 18.0)
        self.assertEqual(p_gst_row["total_amount"], 118.0)
        self.assertEqual(p_est_row["tax_amount"], 0.0)
        self.assertEqual(p_est_row["total_amount"], 50.0)

        # 1 GST sale + 1 Estimate sale
        s_gst = utils.create_bill(cust_id, [{"product_id": "P020", "quantity": 2, "price": 100.0}], bill_type="GST_INVOICE")
        s_est = utils.create_bill(None, [{"product_id": "P020", "quantity": 1, "price": 100.0}], bill_type="ESTIMATE")
        s_est_row = utils.fetch_one("SELECT * FROM bills WHERE id = ?", (s_est,))
        self.assertEqual(s_est_row["tax_amount"], 0.0)
        self.assertTrue(s_est_row["invoice_number"].startswith("EST-"))

        g1 = utils.get_gstr1_report(today, today)
        self.assertEqual(g1["summary"]["total_invoices"], 1)
        self.assertEqual(g1["summary"]["b2b_count"], 1)
        self.assertEqual(g1["summary"]["taxable_value"], 200.0)
        self.assertEqual(g1["summary"]["total_tax"], 36.0)
        self.assertEqual(g1["hsn_summary"][0]["hsn"], "3004")

        g2 = utils.get_gstr2_report(today, today)
        self.assertEqual(g2["summary"]["total_invoices"], 1)
        self.assertEqual(g2["summary"]["taxable_value"], 100.0)
        self.assertEqual(g2["summary"]["total_itc"], 18.0)

        g3 = utils.get_gstr3b_summary(today, today)
        self.assertEqual(g3["output_tax"], 36.0)
        self.assertEqual(g3["input_itc"], 18.0)
        self.assertEqual(g3["net_gst_payable"], 18.0)
        self.assertEqual(g3["itc_carry_forward"], 0.0)


if __name__ == "__main__":
    unittest.main()
