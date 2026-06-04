using UnityEngine;
using Tanks.Complete;
using System.Reflection;

/// <summary>
/// Envuelve TankAI y ajusta sus parámetros según los valores recibidos
/// del servidor Python de análisis adaptativo.
/// </summary>
public class TankAIAdaptive : MonoBehaviour
{
    private TankAI m_TankAI;
    private TankMovement m_Movement;

    // Parámetros base (sin aprendizaje)
    private float m_BasePathfindTime = 0.5f;
    private float m_BaseFireRate = 2.0f;
    private float m_BaseSpeed = 5f;

    // Cache de reflection para evitar búsquedas cada frame
    private FieldInfo m_PathfindTimeField;
    private FieldInfo m_TimeBetweenShotField;

    void Start()
    {
        m_TankAI = GetComponent<TankAI>();
        m_Movement = GetComponent<TankMovement>();

        if (m_TankAI == null)
        {
            Debug.LogError("TankAIAdaptive necesita TankAI en el mismo GameObject");
            return;
        }

        // Cache los campos para no buscarlos cada frame
        m_PathfindTimeField = typeof(TankAI).GetField("m_PathfindTime",
            BindingFlags.NonPublic | BindingFlags.Instance);
        m_TimeBetweenShotField = typeof(TankAI).GetField("m_TimeBetweenShot",
            BindingFlags.NonPublic | BindingFlags.Instance);
    }

    void Update()
    {
        if (m_TankAI == null || AIParameterReceiver.Instance == null)
            return;

        ApplyAdaptiveParams();
    }

    void ApplyAdaptiveParams()
    {
        // ── 1. Velocidad según agresividad ────────────────────────────
        // Alta agresividad = más rápido
        float aggressionSpeed = m_BaseSpeed * (0.7f + AIParameterReceiver.Instance.Aggression * 0.6f);
        m_Movement.m_Speed = aggressionSpeed;

        // ── 2. Frecuencia de pathfinding según nivel IA ────────────────
        // Nivel alto = recalcula más frecuente = más adaptable
        float aiLevelNorm = Mathf.Clamp01(AIParameterReceiver.Instance.AiLevel / 4f);
        float pathfindTime = Mathf.Lerp(0.6f, 0.2f, aiLevelNorm);
        
        if (m_PathfindTimeField != null)
            m_PathfindTimeField.SetValue(m_TankAI, pathfindTime);

        // ── 3. Fire rate según velocidad de disparo del jugador ────────
        // Si el jugador dispara rápido, la IA también
        float fireRateSafe = Mathf.Max(0.01f, AIParameterReceiver.Instance.FireRate);
        float aiFireRate = m_BaseFireRate * (1.0f / fireRateSafe);
        
        if (m_TimeBetweenShotField != null)
            m_TimeBetweenShotField.SetValue(m_TankAI, aiFireRate);

        // ── 4. Si detectamos zona favorita, registramos para intercepción ──
        if (AIParameterReceiver.Instance.InterceptZone)
        {
            // Log para confirmar que se está adaptando
            // En una versión avanzada, modificar la búsqueda de objetivo para interceptar
        }
    }
}