from flask import Flask, request, jsonify
from database import init_db, save_round
from analyzer import analyze
from predictor_claude import predict_player_behavior_claude, enhance_ai_params_claude

app = Flask(__name__)

# ── Inicializar DB al arrancar ────────────────────────────────────────
init_db()

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'message': 'AI server corriendo'})

@app.route('/analyze', methods=['POST'])
def analyze_round():
    """
    Recibe el log de una ronda desde Unity, lo guarda en SQLite
    y devuelve los parámetros ajustados para la IA.
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data received'}), 400
    
    # Guardar en base de datos
    round_id = save_round(data)
    print(f"[Server] Ronda {data.get('roundNumber')} guardada — ID: {round_id}")
    
    # Análisis estadístico base
    params = analyze(data)

    # Análisis predictivo con Claude API (mejora los parámetros)
    prediction = predict_player_behavior_claude(data)
    params = enhance_ai_params_claude(params, prediction)

    return jsonify({
        'roundId':  round_id,
        'params_data': params,
        'prediction': prediction
    })

@app.route('/params', methods=['GET'])
def get_params():
    """
    Unity puede consultar los últimos parámetros sin enviar datos.
    """
    from database import get_all_rounds
    rounds = get_all_rounds()
    
    if not rounds:
        from analyzer import default_params
        return jsonify(default_params())
    
    params = analyze(rounds[-1])
    return jsonify(params)

if __name__ == '__main__':
    print("[Server] Iniciando servidor IA claude en http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)