import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'game.db')

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS rounds (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            round_number    INTEGER,
            shots_fired     INTEGER,
            shots_hit       INTEGER,
            accuracy        REAL,
            round_time      REAL,
            player_won      INTEGER,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS shot_positions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            round_id    INTEGER,
            pos_x       REAL,
            pos_y       REAL,
            FOREIGN KEY (round_id) REFERENCES rounds(id)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS shot_intervals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            round_id    INTEGER,
            interval    REAL,
            FOREIGN KEY (round_id) REFERENCES rounds(id)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS positions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            round_id    INTEGER,
            pos_x       REAL,
            pos_y       REAL,
            pos_z       REAL,
            FOREIGN KEY (round_id) REFERENCES rounds(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("[DB] Base de datos inicializada.")

def save_round(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    
    c.execute('''
        INSERT INTO rounds (round_number, shots_fired, shots_hit, accuracy, round_time, player_won)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        data.get('roundNumber', 0),
        data.get('shotsFired', 0),
        data.get('shotsHit', 0),
        data.get('accuracy', 0.0),
        data.get('roundTime', 0.0),
        1 if data.get('playerWon', False) else 0
    ))
    
    round_id = c.lastrowid
    
    # Guardar posiciones al disparar
    shot_x = data.get('shotPositionX', [])
    shot_y = data.get('shotPositionY', [])
    for x, y in zip(shot_x, shot_y):
        c.execute('INSERT INTO shot_positions (round_id, pos_x, pos_y) VALUES (?, ?, ?)',
                  (round_id, x, y))
    
    # Guardar intervalos entre disparos
    for interval in data.get('shotIntervals', []):
        c.execute('INSERT INTO shot_intervals (round_id, interval) VALUES (?, ?)',
                  (round_id, interval))
    
    # Guardar posiciones de movimiento
    pos_x = data.get('positionX', [])
    pos_y = data.get('positionY', [])
    pos_z = data.get('positionZ', [])
    for x, y, z in zip(pos_x, pos_y, pos_z):
        c.execute('INSERT INTO positions (round_id, pos_x, pos_y, pos_z) VALUES (?, ?, ?, ?)',
                  (round_id, x, y, z))
    
    conn.commit()
    conn.close()
    return round_id

def get_all_rounds():
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM rounds ORDER BY round_number')
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows

def get_shot_positions(round_id=None):
    conn = get_connection()
    c = conn.cursor()
    if round_id:
        c.execute('SELECT * FROM shot_positions WHERE round_id = ?', (round_id,))
    else:
        c.execute('SELECT * FROM shot_positions')
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows