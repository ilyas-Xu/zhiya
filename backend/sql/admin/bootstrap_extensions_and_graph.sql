-- Run this script with a privileged PostgreSQL account before application migrations.
-- It provisions extensions and the AGE graph that normal application users should not create.

SET client_encoding = 'UTF8';

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS age;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

LOAD 'age';
SET search_path = ag_catalog, "$user", public;

SELECT create_graph('career_graph')
WHERE NOT EXISTS (
  SELECT 1 FROM ag_catalog.ag_graph WHERE name = 'career_graph'
);

SET search_path = public;
