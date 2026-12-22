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


def test_pooler_host_with_direct_password():
    config = {
        "SUPABASE_URL": "https://testref.supabase.co",
        "DATABASE_URL": "postgresql://postgres:p@ss@db.testref.supabase.co:5432/postgres",
        "SUPABASE_POOLER_HOST": "aws-0-example.pooler.supabase.com",
    }
    opts = project_connection(config)
    assert opts["user"] == "postgres.testref"
    assert opts["password"] == "p@ss"
    assert opts["host"] == config["SUPABASE_POOLER_HOST"]
    with pytest.raises(ValueError):
        project_connection(dict(config, SUPABASE_POOLER_HOST="other.invalid"))
    with pytest.raises(ValueError):
        project_connection(dict(config, SUPABASE_URL="https://other.supabase.co"))


def test_existing_pooler_admin_uri():
    from pathlib import Path
    import ssl

    options = project_connection({
        "SUPABASE_URL": "https://testref.supabase.co",
        "DATABASE_URL": "postgresql://postgres.testref:example@aws-0-example.pooler.supabase.com:5432/postgres",
    })
    assert options["sslmode"] == "verify-full"
    assert Path(options["sslrootcert"]).is_file()
    ssl.create_default_context(cafile=options["sslrootcert"])
