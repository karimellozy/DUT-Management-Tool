#!/bin/bash
# postgres/init.sh
# Runs once when the Postgres container is first created.
# Creates a separate database for the test suite so test runs
# never touch the live dut_db data.

set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE dut_test_db'
    WHERE NOT EXISTS (
        SELECT FROM pg_database WHERE datname = 'dut_test_db'
    )\gexec

    GRANT ALL PRIVILEGES ON DATABASE dut_test_db TO $POSTGRES_USER;
EOSQL

echo "Test database 'dut_test_db' is ready."
