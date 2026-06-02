import numpy as np
from database import get_all_rounds, get_shot_positions

def analyze(latest_data: dict) -> dict:
    """
    Analiza el historial de rondas y devuelve parámetros ajustados para la IA.
    """
    rounds = get_all_rounds()
    
    if len(rounds) < 2:
        # Pocas rondas — IA en nivel base
        return default_params()
    
    params = default_params()
    
    # ── 1. Agresividad según tasa de victorias del jugador ─────────────
    wins      = sum(1 for r in rounds if r['player_won'])
    win_rate  = wins / len(rounds)
    
    # Si el jugador gana mucho, la IA se vuelve más agresiva
    params['aggression'] = round(min(0.4 + win_rate * 0.6, 1.0), 2)
    
    # ── 2. Velocidad de disparo de la IA ──────────────────────────────
    # Calcular intervalo promedio del jugador entre disparos
    all_intervals = latest_data.get('shotIntervals', [])
    if all_intervals:
        avg_interval    = np.mean(all_intervals)
        # IA dispara un poco más rápido que el jugador
        params['fireRate'] = round(max(avg_interval * 0.8, 0.5), 2)
    
    # ── 3. Zona de disparo favorita del jugador ───────────────────────
    shot_x = latest_data.get('shotPositionX', [])
    shot_y = latest_data.get('shotPositionY', [])
    
    if len(shot_x) >= 5:
        avg_x = float(np.mean(shot_x))
        avg_y = float(np.mean(shot_y))
        params['playerFavoriteZone'] = {'x': round(avg_x, 2), 'y': round(avg_y, 2)}
        params['interceptZone'] = True
    
    # ── 4. Nivel de IA según rondas jugadas ───────────────────────────
    n = len(rounds)
    if n < 3:
        params['aiLevel'] = 1
    elif n < 6:
        params['aiLevel'] = 2
    elif n < 10:
        params['aiLevel'] = 3
    else:
        params['aiLevel'] = 4
    
    # ── 5. Patrón de disparo repetitivo ──────────────────────────────
    if len(all_intervals) >= 4:
        std = float(np.std(all_intervals))
        # Si el jugador dispara con intervalos muy regulares, la IA lo anticipa
        params['predictableFirePattern'] = std < 0.3
    
    print(f"[Analyzer] Rondas analizadas: {n} | WinRate: {win_rate:.0%} | Nivel IA: {params['aiLevel']}")
    return params

def default_params() -> dict:
    return {
        'aiLevel':               1,
        'aggression':            0.4,
        'fireRate':              1.5,
        'moveSpeed':             3.0,
        'interceptZone':         False,
        'playerFavoriteZone':    {'x': 0.0, 'y': 0.0},
        'predictableFirePattern': False
    }