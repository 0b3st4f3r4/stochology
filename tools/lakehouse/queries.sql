-- ============================================================================
-- Stochology Medallion Lakehouse — SQL Reference (DuckDB & PostgreSQL/pgvector)
-- ============================================================================


-- ----------------------------------------------------------------------------
-- A. DuckDB Lakehouse Queries (run via ./tools/stack/stack.sh duckdb)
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
SELECT part, chapter_count, total_words, total_lines
FROM gold.manuscript_parts_mart
ORDER BY part_order;

-- A5. Formal Note sections across numbered chapters
SELECT fn.ch, fn.part, fn.title, fn.word_count, c.has_formal_note
FROM silver.formal_notes fn
JOIN silver.chapters c ON c.num = fn.ch
ORDER BY fn.ch ASC;

-- A6. Historical and empirical cases ordered by cross-chapter reach
SELECT id, case_name, region_period, theme, chapter_count
FROM gold.cases_mart
ORDER BY chapter_count DESC, case_name ASC;


-- ----------------------------------------------------------------------------
-- B. PostgreSQL + pgvector Queries (run via ./tools/stack/stack.sh psql)
-- ----------------------------------------------------------------------------

-- B1. Check vector & full-text search readiness across chunk sources
SELECT * FROM gold.v_vector_readiness;

-- B2. Full-text search across chapters, formal notes, claims, glossary, and cases
SELECT chunk_id, source_type, source_ref, title, section,
       ROUND(ts_rank_cd(tsv, websearch_to_tsquery('english', 'Leontief'))::numeric, 4) AS rank
FROM silver.chunks
WHERE tsv @@ websearch_to_tsquery('english', 'Leontief')
ORDER BY rank DESC, chunk_id
LIMIT 20;

-- B3. Semantic cosine similarity search via pgvector halfvec HNSW (replace :query_vec with 384-d vector)
-- SELECT chunk_id, source_type, source_ref, title, section,
--        1 - (embedding <=> :query_vec::halfvec(384)) AS cosine_similarity
-- FROM silver.chunks
-- WHERE embedding IS NOT NULL
-- ORDER BY embedding <=> :query_vec::halfvec(384)
-- LIMIT 10;


-- ----------------------------------------------------------------------------
-- C. DuckDB Native Graph Views (Replaces Neo4j for Read-Only Traversals)
-- ----------------------------------------------------------------------------

-- C1. Topological summary invariants (S1–S7: 35 quotients, 245 configurations, 83 G1 edges, P7□J(7,3) & lateral bridges; S0 51–55 in silver.chapters)
SELECT * FROM graph.v_topology_summary;

-- C2. Causal cone Cone(S7R5) via recursive SQL
SELECT ancestor_id, target_id, min_hops
FROM graph.v_g1_cone
WHERE target_id = 'S7R5'
ORDER BY min_hops, ancestor_id;

-- C3. Cross-stratum lateral J(7,3) bridges
SELECT * FROM graph.v_j73_lateral_bridges
ORDER BY stratum_a, stratum_b, order_a;

-- C4. Guard-site coverage & Leontief entry-door minimums
SELECT * FROM graph.v_guard_site_coverage;
SELECT * FROM graph.v_leontief_entry_doors;

-- C5. Historical & empirical case traceability to chapters
SELECT case_id, case_name, ch, part, chapter_title, has_formal_note
FROM graph.v_case_traceability
ORDER BY case_id, ch;
