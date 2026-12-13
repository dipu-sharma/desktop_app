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

    def test_fefo_batch_deduction_and_expiring_batches(self):
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P030", "BatchMed", 100.0, "2027-12-01"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P030", 0, 2),
        )
        utils.add_or_update_batch("P030", "B-DEC", "2027-12-01", 5)
        utils.add_or_update_batch("P030", "B-FEB", "2027-02-01", 3)
        self.assertEqual(utils.get_product_stock("P030"), 8)

        # Sale of 4 should consume B-FEB (3) first, then 1 from B-DEC (FEFO)
        utils.create_bill(None, [{"product_id": "P030", "quantity": 4, "price": 100.0}])
        batches = {b["batch_number"]: b["quantity"] for b in utils.get_product_batches("P030")}
        self.assertEqual(batches["B-FEB"], 0)
        self.assertEqual(batches["B-DEC"], 4)
        self.assertEqual(utils.get_product_stock("P030"), 4)

    def test_returns_party_ledger_aging_and_gstr_json(self):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        tax_id = utils.execute_query("INSERT INTO taxes (name, rate) VALUES (?, ?)", ("GST 10%", 10.0))
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, tax_id, product_expiry) VALUES (?, ?, ?, ?, ?)",
            ("P031", "ReturnMed", 100.0, tax_id, "2028-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P031", 10, 2),
        )
        cust_id = utils.execute_query("INSERT INTO customers (name, gst_number) VALUES (?, ?)", ("City Clinic", "27AAAAA0000A1Z5"))
        sup_id = utils.execute_query("INSERT INTO suppliers (name, gst_number) VALUES (?, ?)", ("MedCorp", "27BBBBB0000B1Z5"))

        pid = utils.create_purchase(sup_id, [{"product_id": "P031", "quantity": 2, "price": 50.0}])
        bid = utils.create_bill(cust_id, [{"product_id": "P031", "quantity": 2, "price": 100.0}])
        utils.record_payment(bid, 100.0, "Cash")

        # Sales return of 1 unit (100 + 10 tax = 110)
        utils.create_sales_return(bid, [{"product_id": "P031", "quantity": 1, "price": 100.0}], "Damaged")
        # Purchase return of 1 unit (50 + 5 tax = 55)
        utils.create_purchase_return(pid, [{"product_id": "P031", "quantity": 1, "price": 50.0}], "Excess")

        # Stock: 10 + 2 - 2 + 1 - 1 = 10
        self.assertEqual(utils.get_product_stock("P031"), 10)

        ledger = utils.get_party_ledger("customer", cust_id)
        # Debit 220 - Credit 100 (Pay) - Credit 110 (CN) = 10.0
        self.assertEqual(ledger["closing_balance"], 10.0)

        aging = utils.get_outstanding_aging()
        self.assertEqual(len(aging), 1)
        self.assertEqual(aging[0]["total_due"], 120.0)

        g3 = utils.get_gstr3b_summary(today, today)
        # Output tax: 20 - 10 (CN) = 10; Input ITC: 10 - 5 (DN) = 5; Net = 5
        self.assertEqual(g3["output_tax"], 10.0)
        self.assertEqual(g3["input_itc"], 5.0)
        self.assertEqual(g3["net_gst_payable"], 5.0)

        g1_json = utils.export_gstr1_json(today, today)
        self.assertEqual(len(g1_json["b2b"]), 1)

    def test_dashboard_shortcuts_crud(self):
        defaults = utils.get_dashboard_shortcuts()
        self.assertEqual(len(defaults), 4)

        created = utils.add_dashboard_shortcut("Stock Check", "Inventory", "📋", "F9", "#10b981")
        all_sc = utils.get_dashboard_shortcuts()
        self.assertEqual(len(all_sc), 5)
        self.assertTrue(any(s["id"] == created["id"] and s["target"] == "Inventory" and s["key"] == "F9" for s in all_sc))

        updated = utils.update_dashboard_shortcut(created["id"], "Estimate", "Estimate Bill", "📝", "F10", "#f59e0b")
        self.assertEqual(updated["label"], "Estimate")
        self.assertEqual(updated["target"], "Estimate Bill")
        self.assertEqual(updated["key"], "F10")

        self.assertTrue(utils.delete_dashboard_shortcut(created["id"]))
        self.assertEqual(len(utils.get_dashboard_shortcuts()), 4)
        self.assertFalse(utils.delete_dashboard_shortcut("nonexistent"))

    def test_wholesale_free_qty_scheme(self):
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, product_expiry) VALUES (?, ?, ?, ?)",
            ("P040", "WholesalePack", 100.0, "2028-12-31"),
        )
        utils.execute_query(
            "INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)",
            ("P040", 12, 2),
        )
        # 10 + 2 Free = 12 stock deducted, but billed only for 10 * 100 = 1000
        bid = utils.create_bill(None, [{"product_id": "P040", "quantity": 10, "free_qty": 2, "price": 100.0}])
        bill = utils.fetch_one("SELECT total_amount FROM bills WHERE id = ?", (bid,))
        self.assertEqual(bill["total_amount"], 1000.0)
        self.assertEqual(utils.get_product_stock("P040"), 0)

    def test_firm_profile_igst_credit_limit_and_schedule_h(self):
        from datetime import datetime
        today = datetime.now().strftime("%Y-%m-%d")
        utils.save_firm_profile({"firm_name": "MedHub", "gstin": "27AABCU9603R1ZM", "dl_number": "DL-123", "phone": "9999999999", "state": "MH", "address": "Mumbai"})
        self.assertEqual(utils.get_firm_profile()["firm_name"], "MedHub")

        tax_id = utils.execute_query("INSERT INTO taxes (name, rate) VALUES (?, ?)", ("GST 12%", 12.0))
        utils.execute_query(
            "INSERT INTO products (id, name, product_price, tax_id, salt_composition, schedule_type, prescription_required, product_expiry) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("P050", "Azithro 500", 100.0, tax_id, "Azithromycin", "H1", 1, "2028-12-31"),
        )
        utils.execute_query("INSERT INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, ?, ?)", ("P050", 20, 2))

        # Salt search should find P050
        self.assertEqual(len(utils.search_products("Azithromycin")), 1)

        # Intra-state customer (27...) -> CGST + SGST; Inter-state customer (29...) -> IGST
        c_intra = utils.execute_query("INSERT INTO customers (name, gst_number, credit_limit) VALUES (?, ?, ?)", ("MH Store", "27XXXXX1111X1Z5", 200.0))
        c_inter = utils.execute_query("INSERT INTO customers (name, gst_number, credit_limit) VALUES (?, ?, ?)", ("KA Store", "29YYYYY2222Y1Z5", 0.0))

        b1 = utils.create_bill(c_intra, [{"product_id": "P050", "quantity": 1, "price": 100.0}])
        b1_row = utils.fetch_one("SELECT supply_type, cgst_amount, sgst_amount, igst_amount FROM bills WHERE id = ?", (b1,))
        self.assertEqual(b1_row["supply_type"], "INTRA")
        self.assertEqual(b1_row["cgst_amount"], 6.0)
        self.assertEqual(b1_row["sgst_amount"], 6.0)
        self.assertEqual(b1_row["igst_amount"], 0.0)

        b2 = utils.create_bill(c_inter, [{"product_id": "P050", "quantity": 1, "price": 100.0}])
        b2_row = utils.fetch_one("SELECT supply_type, cgst_amount, sgst_amount, igst_amount FROM bills WHERE id = ?", (b2,))
        self.assertEqual(b2_row["supply_type"], "INTER")
        self.assertEqual(b2_row["igst_amount"], 12.0)

        # Credit limit check: c_intra owes 112, limit is 200 -> new 100 bill exceeds
        allowed, limit, proj = utils.check_customer_credit_limit(c_intra, 100.0)
        self.assertFalse(allowed)
        self.assertEqual(limit, 200.0)
        self.assertEqual(proj, 212.0)

        # Schedule H register should include both bills
        sch = utils.get_schedule_h_register(today, today)
        self.assertEqual(len(sch), 2)
        self.assertEqual(sch[0]["schedule_type"], "H1")

    def test_sidebar_menu_labels_custom_and_reset(self):
        defaults = utils.get_sidebar_menu_labels(is_wholesale=True)
        self.assertEqual(defaults["dashboard"], "🏠 Dashboard")
        self.assertEqual(defaults["sales"], "💰 Wholesale Billing")

        utils.save_sidebar_menu_labels({"dashboard": "🏠 Home", "products": "📦 Items"})
        updated = utils.get_sidebar_menu_labels(is_wholesale=True)
        self.assertEqual(updated["dashboard"], "🏠 Home")
        self.assertEqual(updated["products"], "📦 Items")
        self.assertEqual(updated["sales"], "💰 Wholesale Billing")

        utils.reset_sidebar_menu_labels()
        restored = utils.get_sidebar_menu_labels(is_wholesale=False)
        self.assertEqual(restored["dashboard"], "🏠 Dashboard")
        self.assertEqual(restored["sales"], "💰 Sales")

    def test_encrypted_backup_and_gdrive_status(self):
        import tempfile
        from services import backup_service

        with tempfile.TemporaryDirectory() as tmp:
            backup_dir = os.path.join(tmp, "backups")
            backup_path = backup_service.create_encrypted_backup_file(backup_dir)
            self.assertTrue(os.path.exists(backup_path))
            self.assertTrue(backup_path.endswith(".dsbkp"))
            with open(backup_path, "rb") as fh:
                self.assertNotEqual(fh.read(16), b"SQLite format 3\x00")

            saved_ext = backup_service.save_backup_extension("mybkp")
            self.assertEqual(saved_ext, ".mybkp")
            custom_path = backup_service.create_encrypted_backup_file(backup_dir)
            self.assertTrue(custom_path.endswith(".mybkp"))
            with self.assertRaises(ValueError):
                backup_service.save_backup_extension("bad.ext!")

            self.assertTrue(backup_service.is_gdrive_available())
            status = backup_service.get_gdrive_status()
            self.assertIn("has_credentials", status)
            self.assertIn("connected", status)

            bad_json = os.path.join(tmp, "bad.json")
            with open(bad_json, "w", encoding="utf-8") as fh:
                fh.write('{"invalid": true}')
            with self.assertRaises(ValueError):
                backup_service.save_gdrive_credentials_file(bad_json)


if __name__ == "__main__":
    unittest.main()
