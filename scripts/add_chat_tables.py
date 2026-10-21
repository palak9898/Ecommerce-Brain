# Save as scripts/add_chat_tables.py and run: python -m scripts.add_chat_tables
from data.generators.db_helpers import get_connection

def add_tables():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS chat_sessions (
        session_id    VARCHAR(50) PRIMARY KEY,
        title         VARCHAR(200) NOT NULL,
        created_at    TIMESTAMP DEFAULT now(),
        updated_at    TIMESTAMP DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS chat_messages (
        message_id    SERIAL PRIMARY KEY,
        session_id    VARCHAR(50) REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
        role          VARCHAR(20) NOT NULL, -- 'user' or 'assistant'
        content       TEXT NOT NULL,
        raw_data      JSONB,               -- full structured response
        created_at    TIMESTAMP DEFAULT now()
    );

    CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);
    """)
    conn.commit()
    conn.close()
    print("✅ Chat history tables created successfully in Postgres.")

if __name__ == "__main__":
    add_tables()