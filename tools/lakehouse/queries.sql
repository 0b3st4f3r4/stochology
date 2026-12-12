-- ============================================================================
-- Stochology Medallion Lakehouse — SQL Reference (DuckDB & PostgreSQL/pgvector)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- A. DuckDB Lakehouse Queries (run via ./tools/lakehouse/lakehouse.sh duckdb)
-- ----------------------------------------------------------------------------

-- A1. Verify Lakehouse Medallion inventory
SELECT layer, table_name, row_count, file_bytes, parquet_path
FROM meta.build_manifest
ORDER BY CASE layer WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 WHEN 'gold' THEN 3 ELSE 4 END, table_name;

-- A2. Audit gates from Gold Parquet directly (zero database connection needed)
SELECT *
FROM read_parquet('target/lakehouse/gold/gold_audit_gates_mart.parquet');

-- A3. Non-compensatory Leontief ordering (never weighted sum/average)
SELECT stratum, id, name, sig_e, sig_v, sig_g, sig_min, binding_axes, cone_size, lateral_degree
FROM gold.leontief_orders
ORDER BY sig_min ASC, id ASC;

-- A4. Manuscript size & structure by Part
SELECT part, chapter_count, total_words, total_lines, avg_words_per_chapter
FROM gold.manuscript_parts_mart
ORDER BY part_order;


-- ----------------------------------------------------------------------------
-- B. PostgreSQL + pgvector Queries (run via ./tools/lakehouse/lakehouse.sh psql)
-- ----------------------------------------------------------------------------

-- B1. Check vector & full-text search readiness across chunk sources
SELECT * FROM gold.v_vector_readiness;

-- B2. Full-text search across chapters, Appendix D claims, and Appendix G glossary
SELECT chunk_id, source_type, source_ref, title, section,
       ROUND(ts_rank_cd(tsv, websearch_to_tsquery('english', 'Leontief'))::numeric, 4) AS rank
FROM silver.chunks
WHERE tsv @@ websearch_to_tsquery('english', 'Leontief')
ORDER BY rank DESC, chunk_id
LIMIT 20;

-- B3. Semantic cosine similarity search via pgvector HNSW (replace :query_vec with 384-d vector)
-- SELECT chunk_id, source_type, source_ref, title, section,
--        1 - (embedding <=> :query_vec::vector) AS cosine_similarity
-- FROM silver.chunks
-- WHERE embedding IS NOT NULL
-- ORDER BY embedding <=> :query_vec::vector
-- LIMIT 10;
