#!/usr/bin/env python3
"""
Pedalera - Prueba con audio generado
Genera audio de prueba y analiza
"""

import sys
import numpy as np
from pathlib import Path

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from analyzer import AudioFeatureExtractor
from gp5_mapper import ToneAnalyzer
from renderer import PresetRenderer, TextRenderer
import librosa


import soundfile as sf


def generate_test_audio(duration=5.0, sr=22050, tone_type='clean'):
    """Genera audio de prueba simulando guitarra"""
    t = np.linspace(0, duration, int(duration * sr))
    
    if tone_type == 'clean':
        # Onda limpia (senoidal con armónicos)
        freq = 220  # A3
        audio = np.sin(2 * np.pi * freq * t) * 0.5
        audio += np.sin(2 * np.pi * freq * 2 * t) * 0.25  # 2do armónico
        audio += np.sin(2 * np.pi * freq * 3 * t) * 0.125  # 3er armónico
        
    elif tone_type == 'crunch':
        # Onda con algo de distorsión
        freq = 220
        audio = np.sin(2 * np.pi * freq * t)
        audio = np.tanh(audio * 2) * 0.6  # Soft clipping
        
    elif tone_type == 'high_gain':
        # Onda con mucha distorsión
        freq = 110  # A2 (más grave para metal)
        audio = np.sin(2 * np.pi * freq * t)
        audio = np.tanh(audio * 5) * 0.7  # Hard clipping
        # Añadir ruido para simular high gain
        audio += np.random.normal(0, 0.05, len(t))
    
    # Fade in/out
    fade_len = int(0.1 * sr)
    fade_in = np.linspace(0, 1, fade_len)
    fade_out = np.linspace(1, 0, fade_len)
    audio[:fade_len] *= fade_in
    audio[-fade_len:] *= fade_out
    
    return audio.astype(np.float32), sr


def test_tone(tone_type='clean'):
    """Prueba un tipo de tono específico"""
    
    print(f"\n{'='*60}")
    print(f"🎸 Probando tono: {tone_type.upper()}")
    print('='*60)
    
    # Generar audio
    print("⏳ Generando audio de prueba...")
    audio, sr = generate_test_audio(duration=5.0, tone_type=tone_type)
    
    # Guardar temporal
    temp_path = Path('./temp/test_audio.wav')
    temp_path.parent.mkdir(exist_ok=True)
    sf.write(str(temp_path), audio, sr)
    print(f"✅ Audio generado: {temp_path}")
    
    # Analizar
    print("⏳ Analizando características...")
    analyzer = AudioFeatureExtractor()
    features = analyzer.extract_features(
        temp_path,
        song_name=f"Test {tone_type}",
        artist="Pedalera"
    )
    
    print("📊 Características:")
    print(f"  - Brillo: {features['brightness']:.1f} Hz")
    print(f"  - Distorsión: {features['zero_crossing_rate']:.4f}")
    print(f"  - Rango dinámico: {features['dynamic_range']:.1f} dB")
    print(f"  - Energía: {features['rms_energy']:.4f}")
    
    # Generar preset
    print("⏳ Generando preset GP-5...")
    tone_analyzer = ToneAnalyzer()
    preset = tone_analyzer.analyze(features)
    
    print("✅ PRESET GENERADO:")
    print(f"  📝 Tipo: {preset.description}")
    print(f"  🔊 Amp: {preset.amp_model.value}")
    print(f"  🎚️  Gain: {preset.amp_gain}")
    print(f"  🎛️  Bass: {preset.amp_bass} | Mid: {preset.amp_mid} | Treble: {preset.amp_treble}")
    print(f"  🔇 NR: {preset.nr_level}")
    
    if preset.drive_on:
        print(f"  🎸 Drive: {preset.drive_type} (Gain: {preset.drive_gain})")
    
    if preset.delay_on:
        print(f"  ⏱️  Delay: {preset.delay_type} ({preset.delay_time}ms)")
    
    if preset.reverb_on:
        print(f"  🌊 Reverb: {preset.reverb_type} (Decay: {preset.reverb_decay})")
    
    # Renderizar
    print("⏳ Generando imagen...")
    try:
        renderer = PresetRenderer()
        output_file = Path('./output') / f"test_{tone_type}.png"
        renderer.render_preset(preset, features, output_file)
        print(f"🖼️  Imagen guardada: {output_file}")
    except Exception as e:
        print(f"⚠️  No se pudo generar imagen: {e}")
        renderer = TextRenderer()
        text = renderer.render_preset(preset, features)
        print("📝 Output de texto:")
        print(text[:800] + "...")
    
    # Cleanup
    temp_path.unlink(missing_ok=True)
    
    return preset, features


def main():
    """Prueba todos los tipos de tono"""
    
    print("🎸 PEDALERA - PRUEBA DE ANÁLISIS DE TONO")
    print("=" * 60)
    print()
    
    # Crear directorios
    Path('./temp').mkdir(exist_ok=True)
    Path('./output').mkdir(exist_ok=True)
    
    # Probar diferentes tonos
    tones = ['clean', 'crunch', 'high_gain']
    results = {}
    
    for tone in tones:
        preset, features = test_tone(tone)
        results[tone] = {'preset': preset, 'features': features}
    
    # Resumen
    print("\n" + "=" * 60)
    print("📊 RESUMEN DE RESULTADOS")
    print("=" * 60)
    
    for tone, data in results.items():
        p = data['preset']
        f = data['features']
        print(f"\n{tone.upper()}:")
        print(f"  Amp: {p.amp_model.value} (Gain {p.amp_gain})")
        print(f"  Distorsión detectada: {f['zero_crossing_rate']:.4f}")
        print(f"  Brillo: {f['brightness']:.1f} Hz")
    
    print("\n" + "=" * 60)
    print("✅ PRUEBAS COMPLETADAS")
    print("=" * 60)
    print("\nArchivos generados en ./output/")


if __name__ == '__main__':
    main()
