import requests
import json
from database import get_all_rounds, get_shot_positions

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "tinyllama"

def predict_player_behavior(latest_data: dict) -> dict:
    """
    Usa Ollama para analizar patrones y predecir comportamiento futuro del jugador.
    Devuelve predicciones que mejoran los parámetros de la IA.
    """
    rounds = get_all_rounds()
    
    if len(rounds) < 3:
        return {"prediction": "Pocos datos", "confidence": 0.0}

    print("[Predictor] Conectando con Ollama para análisis...")

    # ── Extraer patrones clave ────────────────────────────────────────
    last_5_rounds = rounds[-5:]
    
    shot_x = latest_data.get('shotPositionX', [])
    shot_y = latest_data.get('shotPositionY', [])
    shot_intervals = latest_data.get('shotIntervals', [])
    
    avg_x = sum(shot_x) / len(shot_x) if shot_x else 0
    avg_y = sum(shot_y) / len(shot_y) if shot_y else 0
    avg_interval = sum(shot_intervals) / len(shot_intervals) if shot_intervals else 0
    
    # ── Preparar prompt para Ollama ────────────────────────────────────
    prompt = f"""You are a tank AI strategist. Analyze this opponent behavior:

OPPONENT DATA (Last {len(last_5_rounds)} rounds):
- Win rate: {sum(1 for r in rounds if r['player_won']) / len(rounds) * 100:.0f}%
- Avg shots/round: {sum(r['shots_fired'] for r in last_5_rounds) / len(last_5_rounds):.1f}
- Last round: {latest_data.get('shotsFired', 0)} shots

SHOOTING PATTERN:
- Position: X={avg_x:.2f}, Y={avg_y:.2f}
- Fire interval: {avg_interval:.2f}s
- Consistency: {'PREDICTABLE' if len(shot_intervals) > 5 and max(shot_intervals) - min(shot_intervals) < 1 else 'VARIABLE'}

SURVIVAL STRATEGY NEEDED:
If AI health < 33%: FLEE and DODGE - prioritize survival, attack only when safe
If AI health > 66%: AGGRESSIVE - corner opponent, pressurize, finish quickly

Based on opponent pattern:
1. Main tactic? (One word: aggressive/defensive/unpredictable)
2. Will repeat? (yes/no/maybe)
3. Confidence? (0-100)
4. AI should: (One action: intercept/ambush/flee/pressure)

JSON only: {{tactic, will_repeat, confidence, ai_action}}"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            analysis = result.get('response', '')
            
            # Parsear respuesta (mejor sería JSON pero Ollama a veces falla)
            prediction = {
                "raw_analysis": analysis,
                "rounds_analyzed": len(rounds),
                "confidence": 0.7  # Default si no parsea bien
            }

            summary = analysis[:150].replace('\n', ' ').strip()
            print(f"[Predictor] Ollama análisis completado: {summary}...")

            return prediction
    except Exception as e:
        print(f"[Predictor] ⚠️ Error conectando con Ollama (timeout o sin respuesta): {e}")
    
    return {"prediction": "Error en análisis", "confidence": 0.0}

def enhance_ai_params(base_params: dict, prediction: dict) -> dict:
    """
    Toma los parámetros base del analizador y los mejora con predicciones de Ollama.
    """
    enhanced = base_params.copy()
    
    # Si Ollama predice que el jugador repetirá el patrón, aumentar intercepción
    if prediction.get('confidence', 0) > 0.6:
        enhanced['interceptZone'] = True
        enhanced['aggression'] = min(enhanced.get('aggression', 0.5) + 0.1, 1.0)
    
    return enhanced