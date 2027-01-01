-- Schema AURA untuk PostgreSQL (Supabase).
-- Dijalankan oleh init_db(); semua perintah idempotent.

CREATE TABLE IF NOT EXISTS tickets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id TEXT UNIQUE NOT NULL,
    complaint TEXT NOT NULL,
    complaint_category TEXT,
    priority TEXT,
    problem_summary TEXT,
    resolution_recommendation TEXT,
    ticket_status TEXT NOT NULL DEFAULT 'OPEN',
    human_authorization_required INTEGER DEFAULT 0,
    escalation_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS approval_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id TEXT NOT NULL
        REFERENCES tickets(ticket_id),
    decision TEXT NOT NULL
        CHECK (decision IN ('APPROVED', 'REJECTED')),
    reviewed_by TEXT NOT NULL,
    review_notes TEXT,
    reviewed_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS business_actions (
       id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
       ticket_id TEXT NOT NULL REFERENCES tickets(ticket_id),
       action_type TEXT NOT NULL,
       action_detail TEXT,
       action_status TEXT NOT NULL DEFAULT 'PENDING'
           CHECK (action_status IN ('PENDING','EXECUTED','FAILED','CANCELLED')),
       created_by TEXT,
       executed_by TEXT,
       execution_note TEXT,
       created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
       executed_at TIMESTAMPTZ
 );
 
CREATE INDEX IF NOT EXISTS idx_tickets_status_created
    ON tickets (ticket_status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_approval_history_ticket
    ON approval_history (ticket_id, id DESC);
