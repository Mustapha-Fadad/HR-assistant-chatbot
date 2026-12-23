"""Offline checks of the SQL gate and Datrics generation/correction loop."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.secure_sql import SqlResult
from nl2sql.pipeline import NL2SQL
from nl2sql.retrieve import Retrieved
from nl2sql.validate import validate


class SQLValidation(unittest.TestCase):
    def test_read_only_cte(self):
        result = validate("WITH offices AS (SELECT city FROM sites) SELECT city FROM offices")
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(result.tables, ["sites"])
        self.assertTrue(result.sql.endswith("LIMIT 200"))

    def test_reject_unsafe_queries(self):
        for sql in (
            "SELECT 1; SELECT 2",
            "DELETE FROM sites",
            "SELECT * FROM public.employees",
            "SELECT * FROM employee_private",
            "SELECT * FROM unknown_table",
            "SELECT current_setting('mnt.role')",
        ):
            with self.subTest(sql=sql):
                result = validate(sql)
                self.assertFalse(result.ok)
                self.assertIsNone(result.sql)
                self.assertTrue(result.errors)


class SQLGeneration(unittest.TestCase):
    def setUp(self):
        kb = Mock()
        kb.exact_match.return_value = None
        kb.retrieve.return_value = Retrieved("L3", 0.0, tables=["sites"])
        kb.table_block.side_effect = str
        self.pipeline = NL2SQL(object(), kb)

    @patch("nl2sql.pipeline.run_as_user")
    @patch("nl2sql.pipeline.llm.chat_json")
    def test_only_corrected_query_reaches_executor(self, generate, execute):
        generate.side_effect = [
            ({"sql": "SELECT city FROM public.sites"}, None),
            ({"sql": "SELECT city FROM sites"}, None),
        ]
        execute.return_value = SqlResult(columns=["city"], rows=[["Sample"]])
        result = self.pipeline.run("List office cities", 35, "employee")
        self.assertEqual(result.status, "ok")
        self.assertTrue(result.corrected)
        self.assertEqual(generate.call_count, 2)
        execute.assert_called_once_with(self.pipeline.conn, 35, "employee", result.sql)
        self.assertEqual(result.sql.split(), "SELECT city FROM sites LIMIT 200".split())

    @patch("nl2sql.pipeline.run_as_user")
    @patch("nl2sql.pipeline.llm.chat_json")
    def test_restricted_query_is_refused_without_retry(self, generate, execute):
        generate.return_value = ({"sql": "SELECT * FROM app_config"}, None)
        result = self.pipeline.run("List office cities", 35, "employee")
        self.assertEqual(result.status, "refused")
        self.assertIsNone(result.attempts[0]["sql"])
        generate.assert_called_once()
        execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
