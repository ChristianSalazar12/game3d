using UnityEngine;
using System.IO;

/// <summary>
/// Captura eventos del jugador humano por ronda y los guarda en JSON.
/// Se conecta a GameManager, TankHealth y TankShooting mediante eventos estáticos.
/// NO modifica ningún script original del proyecto Tanks!
/// </summary>
public class LogManager : MonoBehaviour
{
    public static LogManager Instance;

    // ── Eventos estáticos ─────────────────────────────────────────────
    // Llamar desde GameManager y TankShooting para registrar eventos
    public static System.Action<int>  OnRoundStart;   // int = número de ronda
    public static System.Action<bool> OnRoundEnd;     // bool = playerWon
    public static System.Action<Vector3> OnPlayerShot; // Vector3 = posición al disparar
    public static System.Action       OnPlayerHit;    // bala del jugador impactó

    // ── Estado interno ────────────────────────────────────────────────
    private PlayerData data;
    private float      roundStartTime;
    private float      lastShotTime;
    private float      nextPositionSample;
    private const float POSITION_INTERVAL = 0.5f;

    private GameObject playerTank; // referencia cacheada al tanque del jugador

    // ── Lifecycle ─────────────────────────────────────────────────────
    void Awake()
    {
        Instance = this;
    }

    void OnEnable()
    {
        OnRoundStart  += HandleRoundStart;
        OnRoundEnd    += HandleRoundEnd;
        OnPlayerShot  += HandleShot;
        OnPlayerHit   += HandleHit;
    }

    void OnDisable()
    {
        OnRoundStart  -= HandleRoundStart;
        OnRoundEnd    -= HandleRoundEnd;
        OnPlayerShot  -= HandleShot;
        OnPlayerHit   -= HandleHit;
    }

    void Update()
    {
        if (data == null) return;
        if (Time.time < nextPositionSample) return;

        nextPositionSample = Time.time + POSITION_INTERVAL;

        if (playerTank == null)
            playerTank = GameObject.FindWithTag("Player");

        if (playerTank != null && playerTank.activeInHierarchy)
        {
            Vector3 pos = playerTank.transform.position;
            data.positionX.Add(pos.x);
            data.positionY.Add(pos.y);
            data.positionZ.Add(pos.z);
        }
    }

    // ── Handlers ──────────────────────────────────────────────────────
    void HandleRoundStart(int round)
    {
        data              = new PlayerData();
        data.roundNumber  = round;
        roundStartTime    = Time.time;
        lastShotTime      = 0f;
        nextPositionSample = Time.time;
        playerTank        = null; // se busca de nuevo en Update
        Debug.Log($"[LogManager] Ronda {round} iniciada.");
    }

    void HandleRoundEnd(bool playerWon)
    {
        if (data == null) return;

        data.roundTime  = Time.time - roundStartTime;
        data.playerWon  = playerWon;
        data.accuracy   = data.shotsFired > 0
                          ? (float)data.shotsHit / data.shotsFired
                          : 0f;
        SaveLog();
    }

    void HandleShot(Vector3 position)
    {
        if (data == null) return;

        data.shotsFired++;
        data.shotPositionX.Add(position.x);
        data.shotPositionY.Add(position.y);

        float now = Time.time;
        if (lastShotTime > 0f)
            data.shotIntervals.Add(now - lastShotTime);
        lastShotTime = now;
    }

    void HandleHit()
    {
        if (data == null) return;
        data.shotsHit++;
    }

    // ── Guardar ───────────────────────────────────────────────────────
    void SaveLog()
    {
        string json = JsonUtility.ToJson(data, true);
        string dir  = Application.persistentDataPath + "/RoundLogs";

        if (!Directory.Exists(dir))
            Directory.CreateDirectory(dir);

        string path = $"{dir}/round_{data.roundNumber}.json";
        File.WriteAllText(path, json);
        Debug.Log($"[LogManager] Log guardado: {path}");
    }
}