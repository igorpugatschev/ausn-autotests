# Categorizer Database Schema
## Source: test_pgdb (categorizer)
## Generated: 2026-06-04

## Tables

### rules
| Column | Type | Nullable |
|--------|------|----------|
| id | bigint | NO |
| name | character varying | YES |
| description | character varying | NO |
| data | jsonb | NO |
| enabled | boolean | NO |
| create_time | timestamp with time zone | NO |
| update_time | timestamp with time zone | YES |

### databasechangelog
| Column | Type | Nullable |
|--------|------|----------|
| id | character varying | NO |
| author | character varying | NO |
| filename | character varying | NO |
| dateexecuted | timestamp without time zone | NO |
| orderexecuted | integer | NO |
| exectype | character varying | NO |
| md5sum | character varying | YES |
| description | character varying | YES |
| comments | character varying | YES |
| tag | character varying | YES |
| liquibase | character varying | YES |
| contexts | character varying | YES |
| labels | character varying | YES |
| deployment_id | character varying | YES |

### databasechangeloglock
| Column | Type | Nullable |
|--------|------|----------|
| id | integer | NO |
| locked | boolean | NO |
| lockgranted | timestamp without time zone | YES |
| lockedby | character varying | YES |

### flyway_schema_history
| Column | Type | Nullable |
|--------|------|----------|
| installed_rank | integer | NO |
| version | character varying | YES |
| description | character varying | NO |
| type | character varying | NO |
| script | character varying | NO |
| checksum | integer | YES |
| installed_by | character varying | NO |
| installed_on | timestamp without time zone | NO |
| execution_time | integer | NO |
| success | boolean | NO |

## Notes
- Total rules: 101
- KBK codes stored in rules.data JSONB field
- FNS sections stored in rules.data JSONB field
- Priority stored in rules.data JSONB field
