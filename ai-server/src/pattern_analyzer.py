import numpy as np

def analyze_shooting_patterns(latest_data: dict) -> dict:
    """
    Análisis estadístico profundo de patrones de disparo.
    """
    shot_x = latest_data.get('shotPositionX', [])
    shot_y = latest_data.get('shotPositionY', [])
    shot_intervals = latest_data.get('shotIntervals', [])

    if len(shot_x) < 5:
        return {'has_data': False}

    # Estadísticas
    std_x = float(np.std(shot_x))
    std_y = float(np.std(shot_y))
    avg_x = float(np.mean(shot_x))
    avg_y = float(np.mean(shot_y))
    std_interval = float(np.std(shot_intervals)) if shot_intervals else 999
    avg_interval = float(np.mean(shot_intervals)) if shot_intervals else 0

    # Clasificación
    if std_x < 1.0 and std_y < 0.5:
        zone_type = "PUNTO FIJO"
        zone_confidence = 0.95
    elif std_x < 2.0 and std_y < 1.0:
        zone_type = "ZONA PREFERIDA"
        zone_confidence = 0.85
    elif std_x > 5.0 or std_y > 2.0:
        zone_type = "MÓVIL"
        zone_confidence = 0.3
    else:
        zone_type = "MIXTO"
        zone_confidence = 0.6

    if std_interval < 0.3:
        interval_confidence = 0.9
    elif std_interval < 0.7:
        interval_confidence = 0.7
    else:
        interval_confidence = 0.4

    overall_confidence = (zone_confidence + interval_confidence) / 2

    return {
        'has_data': True,
        'zone_type': zone_type,
        'zone_x': avg_x,
        'zone_y': avg_y,
        'margin_x': max(std_x, 0.5),
        'margin_y': max(std_y, 0.5),
        'interval_avg': avg_interval,
        'interval_std': std_interval,
        'std_x': std_x,
        'std_y': std_y,
        'confidence': overall_confidence
    }
