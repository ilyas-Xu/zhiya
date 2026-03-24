"""project foundation

Revision ID: 20260318_01
Revises:
Create Date: 2026-03-18 12:30:00
"""

from alembic import op
from sqlalchemy import text


revision = "20260318_01"
down_revision = None
branch_labels = None
depends_on = None

REQUIRED_EXTENSIONS = ("vector", "age", "unaccent", "pg_trgm")


def _ensure_required_extensions() -> None:
    bind = op.get_bind()
    installed_extensions = {
        row[0]
        for row in bind.execute(
            text(
                """
                SELECT extname
                FROM pg_extension
                WHERE extname IN ('vector', 'age', 'unaccent', 'pg_trgm')
                """
            )
        )
    }
    missing_extensions = sorted(set(REQUIRED_EXTENSIONS) - installed_extensions)
    if missing_extensions:
        missing_text = ", ".join(missing_extensions)
        raise RuntimeError(
            "Required PostgreSQL extensions are missing: "
            f"{missing_text}. Run the privileged bootstrap script "
            "`backend/sql/admin/bootstrap_extensions_and_graph.sql` "
            "before executing `alembic upgrade head`."
        )


def upgrade() -> None:
    _ensure_required_extensions()
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS stored_files (
            id BIGSERIAL PRIMARY KEY,
            file_name VARCHAR(255) NOT NULL,
            content_type VARCHAR(100) NOT NULL,
            size INTEGER NOT NULL,
            category VARCHAR(50) NOT NULL,
            storage_path VARCHAR(500) NOT NULL,
            owner_role VARCHAR(20) NOT NULL,
            owner_id BIGINT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS students (
            id BIGSERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            age INTEGER NOT NULL CHECK (age >= 15 AND age <= 49),
            school_name VARCHAR(255) NOT NULL,
            degree_level VARCHAR(20) NOT NULL,
            major VARCHAR(100) NOT NULL,
            gpa_value NUMERIC(4,2),
            gpa_scale NUMERIC(3,1),
            gpa_normalized NUMERIC(5,4),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS student_contacts (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id),
            contact_type VARCHAR(20) NOT NULL,
            contact_value VARCHAR(255) NOT NULL,
            is_primary BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE(student_id, contact_type, contact_value)
        );
        CREATE TABLE IF NOT EXISTS student_resume_files (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id),
            file_name VARCHAR(255) NOT NULL,
            file_type VARCHAR(20) NOT NULL,
            storage_path VARCHAR(500) NOT NULL,
            parse_status VARCHAR(30) NOT NULL,
            is_scanned_pdf BOOLEAN,
            parse_error TEXT,
            raw_text TEXT,
            parse_json JSONB,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS student_profiles (
            student_id BIGINT PRIMARY KEY REFERENCES students(id),
            required_fields_json JSONB NOT NULL,
            optional_fields_json JSONB NOT NULL,
            intent_category_ids_json JSONB NOT NULL,
            tags_json JSONB NOT NULL DEFAULT '[]'::jsonb,
            completeness_score NUMERIC(5,2) NOT NULL,
            competitiveness_score NUMERIC(5,2) NOT NULL,
            embedding VECTOR,
            model_name VARCHAR(100),
            version VARCHAR(50) NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS job_categories (
            id BIGSERIAL PRIMARY KEY,
            category_code VARCHAR(50) NOT NULL UNIQUE,
            category_name VARCHAR(100) NOT NULL,
            parent_code VARCHAR(50),
            description TEXT,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS job_import_batches (
            id BIGSERIAL PRIMARY KEY,
            source_file VARCHAR(255) NOT NULL,
            file_type VARCHAR(20) NOT NULL,
            total_rows INTEGER NOT NULL DEFAULT 0,
            valid_rows INTEGER NOT NULL DEFAULT 0,
            dup_rows INTEGER NOT NULL DEFAULT 0,
            error_rows INTEGER NOT NULL DEFAULT 0,
            status VARCHAR(30) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            finished_at TIMESTAMPTZ
        );
        CREATE TABLE IF NOT EXISTS job_raw_records (
            id BIGSERIAL PRIMARY KEY,
            batch_id BIGINT NOT NULL REFERENCES job_import_batches(id),
            job_code VARCHAR(100),
            raw_json JSONB NOT NULL,
            clean_json JSONB,
            parse_status VARCHAR(30) NOT NULL,
            parse_confidence NUMERIC(5,4),
            review_status VARCHAR(30) NOT NULL DEFAULT 'pending',
            error_msg TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id BIGSERIAL PRIMARY KEY,
            job_code VARCHAR(100),
            job_name VARCHAR(255) NOT NULL,
            location VARCHAR(255),
            city VARCHAR(100),
            district VARCHAR(100),
            salary_text VARCHAR(100),
            salary_min_month NUMERIC(12,2),
            salary_max_month NUMERIC(12,2),
            salary_currency VARCHAR(10),
            salary_period VARCHAR(20),
            salary_months INTEGER,
            company_name VARCHAR(255) NOT NULL,
            industry VARCHAR(255),
            company_size VARCHAR(50),
            company_type VARCHAR(50),
            job_desc TEXT NOT NULL,
            company_desc TEXT,
            source_url VARCHAR(500),
            category_id BIGINT REFERENCES job_categories(id),
            job_level VARCHAR(20),
            level_reason TEXT,
            updated_date DATE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE(company_name, job_name)
        );
        CREATE TABLE IF NOT EXISTS job_profiles (
            id BIGSERIAL PRIMARY KEY,
            category_id BIGINT NOT NULL REFERENCES job_categories(id),
            profile_json JSONB NOT NULL,
            sample_size INTEGER NOT NULL,
            sample_rule VARCHAR(50) NOT NULL,
            version VARCHAR(50) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS job_profile_embeddings (
            job_profile_id BIGINT PRIMARY KEY REFERENCES job_profiles(id),
            category_id BIGINT NOT NULL REFERENCES job_categories(id),
            embedding VECTOR NOT NULL,
            model_name VARCHAR(100) NOT NULL,
            version VARCHAR(50) NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS job_embeddings (
            job_id BIGINT PRIMARY KEY REFERENCES jobs(id),
            embedding VECTOR NOT NULL,
            model_name VARCHAR(100) NOT NULL,
            version VARCHAR(50) NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS match_results (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id),
            intent_category_id BIGINT NOT NULL REFERENCES job_categories(id),
            overall_score NUMERIC(5,2) NOT NULL,
            dimension_scores_json JSONB NOT NULL,
            gap_json JSONB NOT NULL,
            advice_json JSONB NOT NULL,
            top_jobs_json JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS report_drafts (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id),
            match_result_id BIGINT NOT NULL REFERENCES match_results(id),
            content_json JSONB NOT NULL,
            editable_sections_json JSONB NOT NULL,
            template_version VARCHAR(50) NOT NULL,
            version VARCHAR(50) NOT NULL,
            status VARCHAR(30) NOT NULL DEFAULT 'draft',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS report_exports (
            id BIGSERIAL PRIMARY KEY,
            student_id BIGINT NOT NULL REFERENCES students(id),
            match_result_id BIGINT NOT NULL REFERENCES match_results(id),
            draft_id BIGINT NOT NULL REFERENCES report_drafts(id),
            pdf_path VARCHAR(500) NOT NULL,
            template_version VARCHAR(50) NOT NULL,
            disclaimer_text TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE TABLE IF NOT EXISTS task_runs (
            id BIGSERIAL PRIMARY KEY,
            task_type VARCHAR(50) NOT NULL,
            task_params JSONB NOT NULL,
            status VARCHAR(30) NOT NULL,
            trace_id VARCHAR(100),
            retry_count INTEGER NOT NULL DEFAULT 0,
            error_msg TEXT,
            started_at TIMESTAMPTZ,
            finished_at TIMESTAMPTZ
        );
        CREATE TABLE IF NOT EXISTS task_dead_letters (
            id BIGSERIAL PRIMARY KEY,
            task_run_id BIGINT NOT NULL REFERENCES task_runs(id),
            task_type VARCHAR(50) NOT NULL,
            payload_json JSONB NOT NULL,
            error_msg TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            resolved_at TIMESTAMPTZ
        );
        CREATE TABLE IF NOT EXISTS review_audit_logs (
            id BIGSERIAL PRIMARY KEY,
            record_id BIGINT NOT NULL,
            record_type VARCHAR(50) NOT NULL,
            operator_id BIGINT NOT NULL,
            action VARCHAR(30) NOT NULL,
            before_json JSONB,
            after_json JSONB,
            comment TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        CREATE INDEX IF NOT EXISTS idx_student_resume_files_student_id ON student_resume_files(student_id);
        CREATE INDEX IF NOT EXISTS idx_student_resume_files_parse_status ON student_resume_files(parse_status);
        CREATE INDEX IF NOT EXISTS idx_job_raw_records_batch_id ON job_raw_records(batch_id);
        CREATE INDEX IF NOT EXISTS idx_job_raw_records_review_status ON job_raw_records(review_status);
        CREATE INDEX IF NOT EXISTS idx_job_raw_records_parse_status ON job_raw_records(parse_status);
        CREATE INDEX IF NOT EXISTS idx_jobs_category_id ON jobs(category_id);
        CREATE INDEX IF NOT EXISTS idx_jobs_job_level ON jobs(job_level);
        CREATE INDEX IF NOT EXISTS idx_match_results_student_created_at ON match_results(student_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_report_drafts_student_updated_at ON report_drafts(student_id, updated_at DESC);
        CREATE INDEX IF NOT EXISTS idx_report_exports_student_created_at ON report_exports(student_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_task_runs_status_type ON task_runs(status, task_type);
        CREATE INDEX IF NOT EXISTS idx_task_dead_letters_created_at ON task_dead_letters(created_at DESC);
        """
    )
def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS review_audit_logs CASCADE;
        DROP TABLE IF EXISTS task_dead_letters CASCADE;
        DROP TABLE IF EXISTS task_runs CASCADE;
        DROP TABLE IF EXISTS report_exports CASCADE;
        DROP TABLE IF EXISTS report_drafts CASCADE;
        DROP TABLE IF EXISTS match_results CASCADE;
        DROP TABLE IF EXISTS job_embeddings CASCADE;
        DROP TABLE IF EXISTS job_profile_embeddings CASCADE;
        DROP TABLE IF EXISTS job_profiles CASCADE;
        DROP TABLE IF EXISTS jobs CASCADE;
        DROP TABLE IF EXISTS job_raw_records CASCADE;
        DROP TABLE IF EXISTS job_import_batches CASCADE;
        DROP TABLE IF EXISTS job_categories CASCADE;
        DROP TABLE IF EXISTS student_profiles CASCADE;
        DROP TABLE IF EXISTS student_resume_files CASCADE;
        DROP TABLE IF EXISTS student_contacts CASCADE;
        DROP TABLE IF EXISTS students CASCADE;
        DROP TABLE IF EXISTS stored_files CASCADE;
        """
    )
