using System;
using System.Collections.Generic;

[Serializable]
public class PlayerData
{
    public int   roundNumber;

    // Posición cada 0.5s
    public List<float> positionX     = new List<float>();
    public List<float> positionY     = new List<float>();
    public List<float> positionZ     = new List<float>();

    // Posición exacta al disparar
    public List<float> shotPositionX = new List<float>();
    public List<float> shotPositionY = new List<float>();

    // Tiempo entre disparos
    public List<float> shotIntervals = new List<float>();

    public int   shotsFired;
    public int   shotsHit;
    public float accuracy;
    public float roundTime;
    public bool  playerWon;
}