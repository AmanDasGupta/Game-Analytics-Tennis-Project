-- 01_create_database.sql
-- Create PostgreSQL database for Tennis Analytics
--
-- NOTE FOR SQL CLIENTS (pgAdmin, DBeaver, VS Code, DataGrip):
-- 1. This database is ALREADY CREATED by 'python scripts/setup_database.py'.
-- 2. In your SQL client, please CONNECT directly to:
--      Database : tennis_analytics
--      Host     : 127.0.0.1 (or localhost)
--      Port     : 5432
--      Username : postgres
-- 3. If you are creating it manually for the first time from the default 'postgres' database:
--      CREATE DATABASE tennis_analytics WITH ENCODING = 'UTF8';

CREATE DATABASE tennis_analytics WITH ENCODING = 'UTF8';