import pytest
from setup_supabase import project_connection


def test_pooler_target_is_restricted():
    config = {
        "SUPABASE_URL": "https://testref.supabase.co",
        "SUPABASE_SETUP_URL": "postgresql://postgres.testref:p%40ss@aws-0-example.pooler.supabase.com:5432/postgres",
    }
    options = project_connection(config)
    assert options["password"] == "p@ss"
    assert options["sslmode"] == "verify-full"
    for wrong in ("evil.example", "supabase.com.example", "pooler.supabase.com.other"):
        with pytest.raises(ValueError):
            project_connection(
                {
                    **config,
                    "SUPABASE_SETUP_URL": config["SUPABASE_SETUP_URL"].replace(
                        "pooler.supabase.com", wrong
                    ),
                }
            )
    for original, replacement in [("testref", "other"), ("5432", "6543")]:
        with pytest.raises(ValueError):
            project_connection(
                {
                    **config,
                    "SUPABASE_SETUP_URL": config["SUPABASE_SETUP_URL"].replace(
                        original, replacement
                    ),
                }
            )
