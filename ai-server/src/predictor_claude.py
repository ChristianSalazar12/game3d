import os
import json
from dotenv import load_dotenv
import anthropic
from database import get_all_rounds
from pattern_analyzer import analyze_shooting_patterns

# Cargar variables de entorno
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
ANTHROPIC_MODEL = os.getenv('ANTHROPIC_MODEL', 'claude-3-5-sonnet-20241022')

def predict_player_behavior_claude(latest_data: dict) -> dict:
    """
    Usa Claude (API Anthropic) para analizar patrones y predecir comportamiento futuro.
    MUCHO más rápido y preciso que Ollama local.
    """

    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY.startswith('sk-ant-tu-'):
        print("[Predictor] ⚠️ API Key no configurada. Usando valores por defecto.")
        return {"prediction": "API Key no configurada", "confidence": 0.0}

    rounds = get_all_rounds()

    if len(rounds) < 3:
        return {"prediction": "Pocos datos", "confidence": 0.0}

    print("[Predictor] Conectando con Claude API...")

    # ── Extraer patrones clave ────────────────────────────────────────
    last_5_rounds = rounds[-5:]

    shot_x = latest_data.get('shotPositionX', [])
    shot_y = latest_data.get('shotPositionY', [])
    shot_intervals = latest_data.get('shotIntervals', [])

    avg_x = sum(shot_x) / len(shot_x) if shot_x else 0
    avg_y = sum(shot_y) / len(shot_y) if shot_y else 0
    avg_interval = sum(shot_intervals) / len(shot_intervals) if shot_intervals else 0

    win_rate = sum(1 for r in rounds if r['player_won']) / len(rounds) * 100

    # ── Análisis profundo de patrones ─────────────────────────────────
    pattern = analyze_shooting_patterns(latest_data)

    if not pattern.get('has_data'):
        pattern_summary = "Datos insuficientes para análisis"
        confidence_base = 0.0
    else:
        pattern_summary = f"""
ANÁLISIS DETALLADO DEL JUGADOR (Ronda {len(rounds)}):

🎯 ZONA DE DISPARO:
- Tipo: {pattern['zone_type']}
- Ubicación: X = {pattern['zone_x']:.2f} ± {pattern['margin_x']:.2f}
- Ubicación: Y = {pattern['zone_y']:.2f} ± {pattern['margin_y']:.2f}
- Desv. Estándar X: {pattern['std_x']:.3f} | Y: {pattern['std_y']:.3f}

⏱️ PATRÓN TEMPORAL:
- Intervalo promedio entre disparos: {pattern['interval_avg']:.2f}s
- Desv. Estándar: {pattern['interval_std']:.3f}s
- Regularidad: {'MUY REGULAR (std<0.3)' if pattern['interval_std'] < 0.3 else 'REGULAR (std<0.7)' if pattern['interval_std'] < 0.7 else 'IRREGULAR (std>0.7)'}

📊 ESTADÍSTICAS GENERALES:
- Total rondas jugadas: {len(rounds)}
- Tasa de victoria jugador: {win_rate:.0f}%
- Disparos en última ronda: {latest_data.get('shotsFired', 0)}

BASE DE CONFIANZA (automática): {pattern['confidence']:.0%}
"""
        confidence_base = pattern['confidence']

    # ── Prompt para Claude ────────────────────────────────────────────
    prompt = f"""Eres un analizador experto de patrones de combate en videojuegos.

{pattern_summary}

INSTRUCCIONES CRÍTICAS:
1. El parámetro 'confidence' DEBE basarse en los números anteriores (std, tipo de zona)
2. Si zone_type = PUNTO FIJO (std<1): confianza MÍNIMO 85%
3. Si zone_type = ZONA PREFERIDA (std<2): confianza MÍNIMO 75%
4. Si zone_type = MÓVIL (std>5): confianza MÁXIMO 45%
5. Si interval_std < 0.3: ADD 20% extra a confianza
6. NUNCA digas confianza < base_confidence

PREDICCIÓN REQUERIDA:
1. ¿Repetirá este patrón en la próxima ronda? (sí/no/probablemente)
2. ¿Dónde disparará? (zona exacta con margen)
3. ¿Cada cuánto tiempo? (intervalo esperado)
4. ¿Confianza general? (MÍNIMO {confidence_base:.0%}, MÁXIMO 95%)
5. ¿Acción recomendada para IA? (interceptar_zona / presionar / defender / ambuscar)

RESPONDE SOLO EN JSON, sin otra explicación:
{{"will_repeat": "sí/no/probablemente", "prediction_zone": "X=... ± ..., Y=... ± ...", "prediction_interval": "cada ... segundos", "confidence": numero_entero_0_100, "ai_action": "intercept/pressure/defend/ambush"}}"""

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        message = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=200,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text

        # Intentar parsear JSON
        try:
            # Buscar JSON en la respuesta
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                analysis = json.loads(json_str)
            else:
                analysis = {}
        except json.JSONDecodeError:
            analysis = {"raw": response_text}

        prediction = {
            "raw_analysis": response_text[:200],
            "analysis": analysis,
            "rounds_analyzed": len(rounds),
            "confidence": analysis.get('confidence', 70)
        }

        summary = str(analysis).replace('\n', ' ')[:120]
        confidence = analysis.get('confidence', 0)
        print(f"[Predictor] Claude análisis completado: {summary}... | Confianza: {confidence}%")

        return prediction

    except anthropic.APIError as e:
        print(f"[Predictor] ❌ Error con Claude API: {e}")
        return {"prediction": "Error API", "confidence": 0.0}

def enhance_ai_params_claude(base_params: dict, prediction: dict) -> dict:
    """
    Mejora los parámetros base con análisis de Claude.
    """
    enhanced = base_params.copy()

    analysis = prediction.get('analysis', {})
    confidence = analysis.get('confidence', 0)
    ai_action = analysis.get('ai_action', '').lower()

    # Aplicar cambios según recomendación de Claude
    if confidence > 70:
        if 'flee' in ai_action or 'huir' in ai_action:
            enhanced['aggression'] = max(enhanced.get('aggression', 0.5) - 0.2, 0.2)
            enhanced['moveSpeed'] = min(enhanced.get('moveSpeed', 3.0) + 1.5, 6.0)
        elif 'interceptar' in ai_action or 'intercept' in ai_action:
            enhanced['interceptZone'] = True
            enhanced['aggression'] = min(enhanced.get('aggression', 0.5) + 0.2, 1.0)
        elif 'presionar' in ai_action or 'pressure' in ai_action:
            enhanced['aggression'] = min(enhanced.get('aggression', 0.5) + 0.3, 1.0)

    return enhanced
