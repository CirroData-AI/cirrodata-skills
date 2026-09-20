import argparse

from scripts import import_issue_evidence


def make_args(tmp_path, issue_text, **overrides):
    issue_file = tmp_path / "issue.yaml"
    issue_file.write_text(issue_text, encoding="utf-8")
    values = {
        "issue_file": str(issue_file),
        "ci_log_file": None,
        "sql_file": None,
        "expected_file": None,
        "actual_file": None,
        "explain_on_file": None,
        "explain_off_file": None,
        "issue_url": None,
        "ci_url": None,
        "source": "issue_or_ci",
        "confidence": None,
        "note": None,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def test_imports_nested_localization_reproduction(tmp_path):
    args = make_args(
        tmp_path,
        """schema_version: cirrodata.localization-input/v1
reproduction:
  sql: select 1 from t
  expected: query succeeds
  actual: planner rejected the query
""",
    )

    imported, _sources, warnings = import_issue_evidence.build_import(args)

    assert imported["minimal_reproduction_sql"] == "select 1 from t"
    assert imported["expected_result"] == "query succeeds"
    assert imported["actual_result"] == "planner rejected the query"
    assert imported["reproduction"]["confidence"] == "medium"
    assert warnings == []


def test_explicit_files_override_localization_reproduction(tmp_path):
    sql_file = tmp_path / "repro.sql"
    sql_file.write_text("select 2 from t", encoding="utf-8")
    args = make_args(
        tmp_path,
        """schema_version: cirrodata.localization-input/v1
reproduction:
  sql: select 1 from t
  expected: query succeeds
  actual: planner rejected the query
""",
        sql_file=str(sql_file),
    )

    imported, _sources, warnings = import_issue_evidence.build_import(args)

    assert imported["minimal_reproduction_sql"] == "select 2 from t"
    assert warnings == []


def test_yaml_null_result_is_imported_as_sql_null(tmp_path):
    args = make_args(
        tmp_path,
        """schema_version: cirrodata.localization-input/v1
reproduction:
  sql: select cast(1.01 as date)
  expected: NULL
  actual: 2000-01-01
""",
    )

    imported, _sources, warnings = import_issue_evidence.build_import(args)

    assert imported["expected_result"] == "NULL"
    assert imported["actual_result"] == "2000-01-01"
    assert warnings == []


def test_ignores_nested_fields_for_unrelated_schema(tmp_path):
    args = make_args(
        tmp_path,
        """schema_version: unrelated/v1
reproduction:
  sql: select 1 from t
  expected: query succeeds
  actual: planner rejected the query
""",
    )

    imported, _sources, warnings = import_issue_evidence.build_import(args)

    assert "minimal_reproduction_sql" not in imported
    assert len(warnings) == 3
