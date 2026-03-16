#!/usr/bin/env python3
"""
Pedalera - Script de Prueba
Prueba el análisis de audio sin necesidad de Telegram
"""

import sys
import asyncio
from pathlib import Path

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from audio import AudioProcessor
from analyzer import AudioFeatureExtractor
from gp5_mapper import ToneAnalyzer
from renderer import PresetRenderer, TextRenderer


async def test_with_youtube(url: str):
    """Prueba completa con un link de YouTube"""
    
    print("🎸 Pedalera - Prueba de Análisis")
    print("=" * 50)
    print(f"URL: {url}")
    print()
    
    # Inicializar componentes
    audio_proc = AudioProcessor(temp_path='./temp', output_path='./output')
    analyzer = AudioFeatureExtractor()
    tone_analyzer = ToneAnalyzer()
    
    # Intentar usar renderer de imagen, fallback a texto
    try:
        renderer = PresetRenderer()
        use_image = True
    except:
        renderer = TextRenderer()
        use_image = False
    
    job_id = "test_001"
    
    # Paso 1: Descargar
    print("⏳ Paso 1/4: Descargando audio...")
    audio_path = await audio_proc.download_youtube(url, job_id)
    
    if not audio_path:
        print("❌ Error descargando audio")
        return
    
    print(f"✅ Audio descargado: {audio_path}")
    print()
    
    # Paso 2: Extraer guitarra (o usar original)
    print("⏳ Paso 2/4: Preparando audio...")
    guitar_path = await audio_proc.extract_guitar_stem(audio_path, job_id)
    print(f"✅ Audio listo: {guitar_path}")
    print()
    
    # Paso 3: Analizar
    print("⏳ Paso 3/4: Analizando características...")
    features = analyzer.extract_features(
        guitar_path,
        song_name="Test Song",
        artist="YouTube"
    )
    
    print("📊 Características extraídas:")
    print(f"  - Duración: {features['duration']:.1f}s")
    print(f"  - Brillo: {features['brightness']:.1f} Hz")
    print(f"  - Distorsión: {features['zero_crossing_rate']:.4f}")
    print(f"  - Rango dinámico: {features['dynamic_range']:.1f} dB")
    print(f"  - Tempo: {features['tempo']:.1f} BPM")
    print()
    
    # Paso 4: Generar preset
    print("⏳ Paso 4/4: Generando preset GP-5...")
    preset = tone_analyzer.analyze(features)
    
    print("✅ Preset generado:")
    print(f"  - Tipo: {preset.description}")
    print(f"  - Amp: {preset.amp_model.value}")
    print(f"  - Gain: {preset.amp_gain}")
    print(f"  - NR: {preset.nr_level}")
    print()
    
    # Renderizar output
    if use_image:
        output_file = Path('./output') / f"pedalera_{job_id}.png"
        buffer = renderer.render_preset(preset, features, output_file)
        print(f"🖼️  Imagen generada: {output_file}")
    else:
        text_output = renderer.render_preset(preset, features)
        print("📝 Output de texto:")
        print(text_output)
    
    # Cleanup
    audio_proc.cleanup(job_id)
    print()
    print("✅ Prueba completada!")


def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Prueba Pedalera sin Telegram')
    parser.add_argument('url', help='URL de YouTube a analizar')
    
    args = parser.parse_args()
    
    asyncio.run(test_with_youtube(args.url))


if __name__ == '__main__':
    main()
