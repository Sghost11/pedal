# Pedalera 🎸

Bot de Telegram que analiza canciones de YouTube y genera presets para la pedalera **Valeton GP-5**.

## Concepto

1. Usuario envía link de YouTube
2. Bot analiza el tono de guitarra (distorsión, EQ, efectos)
3. Genera un preset/preset chain para Valeton GP-5
4. Envía los parámetros como imagen o archivo

## Especificaciones Valeton GP-5

La GP-5 es una pedalera multiefectos compacta con:

### Amplificadores (17 modelos)
- Dark Twin (Fender Twin)
- Brit Blues (Vox AC30)
- Brit 800 (Marshall JCM800)
- US HiGain (Mesa Boogie)
- Treadplate (Dual Rectifier)
- etc.

### Efectos
- NR (Noise Reduction): 0-30
- Gate: Threshold, Decay
- Compresor: Attack, Release, Ratio, Level
- Wah
- Overdrive/Distortion: Drive, Tone, Level
- EQ: Bass, Mid, Treble
- Modulaciones: Chorus, Phaser, Flanger, Tremolo
- Delay: Time, Feedback, Mix
- Reverb: Room, Hall, Plate, Spring

### Estructura de Cadena de Señal
```
NR → Comp → Wah → Drive → Amp → EQ → Mod → Delay → Reverb
```

## Flujo de Análisis

1. **Descargar audio** de YouTube
2. **Separar guitarra** (Demucs stem separation)
3. **Análisis de características**:
   - Spectral Centroid (brillo/treble)
   - Zero Crossing Rate (distorsión)
   - Spectral Flatness (saturación)
   - RMS Energy (volumen/compression)
   - Dynamic Range
4. **Mapeo a parámetros GP-5**:
   - Brillo alto → Treble +, Amp brillante
   - Distorsión alta → High Gain amp, Drive +
   - Rango dinámico bajo → Compresión
   - etc.

## Estructura del Proyecto

```
pedalera/
├── bot/              # Bot Telegram
├── src/
│   ├── audio.py      # Procesamiento de audio
│   ├── analyzer.py   # Análisis de tono
│   └── gp5_mapper.py # Mapeo a parámetros GP-5
├── presets/          # Presets generados
└── templates/        # Plantillas de UI
```

## Uso

```
/start → Iniciar bot
<Link YouTube> → Analizar y generar preset
```

## Salida

El bot genera una imagen tipo la que mostraste con:
- Nombre de canción/artista
- Pipeline usado
- Parámetros del GP-5 (Amp, NR, Drive, EQ, etc.)
- Descripción del tono
