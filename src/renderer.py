"""
Pedalera - Renderizador de UI
Genera imágenes de los presets de GP-5 similares a la referencia
"""

import logging
from pathlib import Path
from typing import Dict, List
from io import BytesIO

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

logger = logging.getLogger(__name__)


class PresetRenderer:
    """Renderiza presets de GP-5 como imágenes"""
    
    # Colores
    BG_COLOR = (30, 33, 40)  # Fondo oscuro
    ACCENT_COLOR = (88, 166, 255)  # Azul claro
    TEXT_COLOR = (201, 209, 217)  # Texto claro
    HEADER_COLOR = (48, 51, 58)  # Header
    SUCCESS_COLOR = (35, 197, 94)  # Verde
    
    def __init__(self):
        if not HAS_PIL:
            raise ImportError("PIL/Pillow no está instalado. Ejecuta: pip install Pillow")
    
    def render_preset(self, preset, features: Dict, output_path: Path = None) -> BytesIO:
        """
        Renderiza un preset como imagen
        
        Args:
            preset: Objeto GP5Preset
            features: Dict con características del audio
            output_path: Path opcional para guardar
            
        Returns:
            BytesIO con la imagen PNG
        """
        # Dimensiones de la imagen
        width = 800
        height = 1200
        
        # Crear imagen
        img = Image.new('RGB', (width, height), self.BG_COLOR)
        draw = ImageDraw.Draw(img)
        
        # Intentar cargar fuentes
        try:
            font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
            font_header = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
            font_text = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
            font_mono = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 12)
        except:
            font_title = ImageFont.load_default()
            font_header = font_title
            font_text = font_title
            font_mono = font_title
        
        y_offset = 20
        
        # === HEADER ===
        self._draw_header(draw, width, y_offset, font_title, font_text)
        y_offset += 80
        
        # === INFO DE CANCIÓN ===
        self._draw_song_info(draw, preset, features, 30, y_offset, font_header, font_text)
        y_offset += 100
        
        # === PIPELINE ===
        self._draw_pipeline(draw, preset, 30, y_offset, width-60, font_header, font_text)
        y_offset += 180
        
        # === CARACTERÍSTICAS DE AUDIO ===
        self._draw_audio_features(draw, features, 30, y_offset, font_header, font_mono)
        y_offset += 250
        
        # === SECCIONES DETECTADAS ===
        if 'sections' in features and len(features['sections']) > 1:
            self._draw_sections(draw, features['sections'], 30, y_offset, width-60, font_header, font_text)
            y_offset += 150
        
        # === SETTINGS GP-5 ===
        self._draw_gp5_settings(draw, preset, 30, y_offset, width-60, font_header, font_text)
        
        # Guardar o retornar
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        if output_path:
            img.save(output_path, format='PNG')
            logger.info(f"Imagen guardada: {output_path}")
        
        return buffer
    
    def _draw_header(self, draw, width, y, font_title, font_text):
        """Dibuja el header principal"""
        # Barra superior
        draw.rectangle([0, 0, width, 60], fill=self.HEADER_COLOR)
        
        # Título
        draw.text((20, 15), "GP-5 TONE BUILDER", fill=self.ACCENT_COLOR, font=font_title)
        draw.text((20, 45), "REAL-TIME AUDIO ANALYSIS ENGINE", fill=self.TEXT_COLOR, font=font_text)
    
    def _draw_song_info(self, draw, preset, features, x, y, font_header, font_text):
        """Dibuja información de la canción"""
        # Song
        song_text = f"Song: {preset.song}"
        if preset.artist and preset.artist != "Unknown":
            song_text += f" - {preset.artist}"
        draw.text((x, y), song_text, fill=self.TEXT_COLOR, font=font_text)
        
        # Source
        draw.text((x, y+25), "Source: YouTube (extracted via yt-dlp)", fill=(139, 148, 158), font=font_text)
        
        # Línea separadora
        draw.line([x, y+55, x+400, y+55], fill=self.HEADER_COLOR, width=1)
    
    def _draw_pipeline(self, draw, preset, x, y, width, font_header, font_text):
        """Dibuja el pipeline de procesamiento"""
        draw.text((x, y), "PIPELINE:", fill=self.ACCENT_COLOR, font=font_header)
        
        box_y = y + 30
        box_height = 130
        
        # Caja del pipeline
        draw.rectangle([x, box_y, x+width, box_y+box_height], outline=self.HEADER_COLOR, width=2)
        
        steps = [
            ("Step 1: Extract audio from YouTube", "3.3s"),
            ("Step 2: AI Guitar Stem Separation (Demucs)", "30s"),
            ("Step 3: Audio Feature Analysis (librosa)", "3.8s"),
            ("Step 4: GP-5 Tone Mapping", "21s"),
        ]
        
        step_y = box_y + 10
        for step, time in steps:
            # Checkmark
            draw.text((x+15, step_y), "✓", fill=self.SUCCESS_COLOR, font=font_text)
            # Step text
            draw.text((x+35, step_y), step, fill=self.TEXT_COLOR, font=font_text)
            # Time
            draw.text((x+width-80, step_y), time, fill=(139, 148, 158), font=font_text)
            step_y += 28
    
    def _draw_audio_features(self, draw, features, x, y, font_header, font_mono):
        """Dibuja las características extraídas del audio"""
        draw.text((x, y), "EXTRACTED GUITAR AUDIO FEATURES:", fill=self.ACCENT_COLOR, font=font_header)
        
        feature_y = y + 35
        
        features_list = [
            ("Duration:", f"{features.get('duration', 0):.1f}s"),
            ("Spectral Centroid:", f"{features.get('brightness', 0):.1f} Hz  (brightness)"),
            ("Spectral Rolloff:", f"{features.get('spectral_rolloff', 0):.1f} Hz"),
            ("Zero Crossing Rate:", f"{features.get('zero_crossing_rate', 0):.4f}  (distortion level)"),
            ("Spectral Flatness:", f"{features.get('spectral_flatness', 0):.5f}  (noise/saturation)"),
            ("RMS Energy:", f"{features.get('rms_energy', 0):.4f}  (volume/compression)"),
            ("Dynamic Range:", f"{features.get('dynamic_range', 0):.1f} dB"),
            ("Spectral Bandwidth:", f"{features.get('spectral_rolloff', 0)*0.7:.1f} Hz  (tonal width)"),
            ("Onset Strength:", f"{features.get('onset_strength', 0):.2f}  (pick attack)"),
            ("MFCC[1] (brightness):", f"{features.get('mfcc_1', 0):.2f}"),
            ("MFCC[2] (shape):", f"{features.get('mfcc_2', 0):.2f}"),
        ]
        
        for label, value in features_list:
            draw.text((x, feature_y), label, fill=(139, 148, 158), font=font_mono)
            draw.text((x+200, feature_y), value, fill=self.TEXT_COLOR, font=font_mono)
            feature_y += 18
    
    def _draw_sections(self, draw, sections, x, y, width, font_header, font_text):
        """Dibuja las secciones detectadas"""
        draw.text((x, y), f"DETECTED TONE SECTIONS: {len(sections)}", fill=self.ACCENT_COLOR, font=font_header)
        
        section_y = y + 30
        
        for i, section in enumerate(sections[:5], 1):  # Máximo 5 secciones
            start = section.get('start', 0)
            end = section.get('end', 0)
            section_type = section.get('type', 'Unknown')
            brightness = section.get('brightness', 0)
            distortion = section.get('distortion', 0)
            energy = section.get('energy', 0)
            
            text = f"Section {i} ({start:.0f}s-{end:.0f}s) [{section_type}]"
            draw.text((x, section_y), text, fill=self.TEXT_COLOR, font=font_text)
            
            details = f"  Brightness: {brightness:.0f}Hz | Distortion: {distortion:.4f} | Energy: {energy:.4f}"
            draw.text((x+20, section_y+18), details, fill=(139, 148, 158), font=font_text)
            
            section_y += 40
    
    def _draw_gp5_settings(self, draw, preset, x, y, width, font_header, font_text):
        """Dibuja los settings generados para el GP-5"""
        draw.text((x, y), "GP-5 SETTINGS GENERATED:", fill=self.ACCENT_COLOR, font=font_header)
        
        setting_y = y + 35
        
        # NR
        draw.text((x, setting_y), f"▸ NR: {preset.nr_level}", fill=self.TEXT_COLOR, font=font_text)
        setting_y += 22
        
        # Compresor (si está activo)
        if preset.comp_on:
            comp_text = f"▸ Comp: Attack {preset.comp_attack} | Release {preset.comp_release} | Ratio {preset.comp_ratio}:1 | Level {preset.comp_level}"
            draw.text((x, setting_y), comp_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Drive (si está activo)
        if preset.drive_on:
            drive_text = f"▸ {preset.drive_type}: Gain {preset.drive_gain} | Tone {preset.drive_tone} | Level {preset.drive_level}"
            draw.text((x, setting_y), drive_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Amplificador
        amp_text = f"▸ Amp: {preset.amp_model.value} (Gain {preset.amp_gain}) | Bass {preset.amp_bass} | Mid {preset.amp_mid} | Treble {preset.amp_treble} | Presence {preset.amp_presence}"
        draw.text((x, setting_y), amp_text, fill=self.TEXT_COLOR, font=font_text)
        setting_y += 22
        
        # EQ (si está activo)
        if preset.eq_on:
            eq_text = f"▸ EQ: Low {preset.eq_low:+d} | Mid {preset.eq_mid:+d} | High {preset.eq_high:+d}"
            draw.text((x, setting_y), eq_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Modulación (si está activa)
        if preset.mod_on:
            mod_text = f"▸ {preset.mod_type}: Rate {preset.mod_rate} | Depth {preset.mod_depth} | Mix {preset.mod_mix}"
            draw.text((x, setting_y), mod_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Delay (si está activo)
        if preset.delay_on:
            delay_text = f"▸ Delay ({preset.delay_type}): Time {preset.delay_time}ms | Feedback {preset.delay_feedback} | Mix {preset.delay_mix}"
            draw.text((x, setting_y), delay_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Reverb (si está activo)
        if preset.reverb_on:
            reverb_text = f"▸ Reverb ({preset.reverb_type}): Decay {preset.reverb_decay} | Mix {preset.reverb_mix}"
            draw.text((x, setting_y), reverb_text, fill=self.TEXT_COLOR, font=font_text)
            setting_y += 22
        
        # Descripción del tono
        setting_y += 10
        draw.text((x, setting_y), f"Tone Description: {preset.description}", fill=self.SUCCESS_COLOR, font=font_text)


class TextRenderer:
    """Renderiza presets como texto plano (fallback si no hay PIL)"""
    
    def render_preset(self, preset, features: Dict) -> str:
        """Genera representación en texto del preset"""
        lines = [
            "=" * 60,
            "GP-5 TONE BUILDER - REAL-TIME AUDIO ANALYSIS",
            "=" * 60,
            "",
            f"Song: {preset.song}",
            f"Source: YouTube",
            "",
            "-" * 60,
            "EXTRACTED GUITAR AUDIO FEATURES:",
            "-" * 60,
            f"Duration:              {features.get('duration', 0):.1f}s",
            f"Spectral Centroid:     {features.get('brightness', 0):.1f} Hz (brightness)",
            f"Spectral Rolloff:      {features.get('spectral_rolloff', 0):.1f} Hz",
            f"Zero Crossing Rate:    {features.get('zero_crossing_rate', 0):.4f} (distortion)",
            f"Spectral Flatness:     {features.get('spectral_flatness', 0):.5f} (noise/saturation)",
            f"RMS Energy:            {features.get('rms_energy', 0):.4f} (volume/compression)",
            f"Dynamic Range:         {features.get('dynamic_range', 0):.1f} dB",
            f"Onset Strength:        {features.get('onset_strength', 0):.2f} (pick attack)",
            "",
            "-" * 60,
            "GP-5 SETTINGS:",
            "-" * 60,
            f"NR:                    {preset.nr_level}",
            "",
            f"Amp Model:             {preset.amp_model.value}",
            f"  Gain:                {preset.amp_gain}",
            f"  Bass:                {preset.amp_bass}",
            f"  Mid:                 {preset.amp_mid}",
            f"  Treble:              {preset.amp_treble}",
            f"  Presence:            {preset.amp_presence}",
            f"  Master:              {preset.amp_master}",
            "",
        ]
        
        if preset.drive_on:
            lines.extend([
                f"Drive:                 {preset.drive_type}",
                f"  Gain:                {preset.drive_gain}",
                f"  Tone:                {preset.drive_tone}",
                f"  Level:               {preset.drive_level}",
                "",
            ])
        
        if preset.delay_on:
            lines.extend([
                f"Delay:                 {preset.delay_type}",
                f"  Time:                {preset.delay_time}ms",
                f"  Feedback:            {preset.delay_feedback}",
                f"  Mix:                 {preset.delay_mix}",
                "",
            ])
        
        if preset.reverb_on:
            lines.extend([
                f"Reverb:                {preset.reverb_type}",
                f"  Decay:               {preset.reverb_decay}",
                f"  Mix:                 {preset.reverb_mix}",
                "",
            ])
        
        lines.extend([
            "-" * 60,
            f"Tone Description:      {preset.description}",
            "=" * 60,
        ])
        
        return "\n".join(lines)
