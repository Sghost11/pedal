"""
Pedalera - Mapeo de Análisis de Audio a Parámetros Valeton GP-5

Convierte características de audio en configuraciones de pedalera.
"""

import logging
from dataclasses import dataclass
from typing import Optional, List, Dict
from enum import Enum

logger = logging.getLogger(__name__)


class AmpModel(Enum):
    """Modelos de amplificador disponibles en GP-5"""
    DARK_TWIN = "Dark Twin"          # Fender Twin Reverb - Clean/warm
    DELUXE_COMBO = "Deluxe Combo"    # Fender Deluxe - Clean slight breakup
    BRIGHT_CHIME = "Bright Chime"    # Vox AC30 - Jangly clean
    BRIT_BLUES = "Brit Blues"        # Marshall Bluesbreaker - Blues crunch
    BRIT_800 = "Brit 800"           # Marshall JCM800 - Classic rock
    US_HI_GAIN = "US HiGain"         # Mesa Boogie Mark - High gain clean
    TREADPLATE = "Treadplate"        # Mesa Dual Rectifier - Metal
    ORNG_ROCKER = "Orng Rocker"      # Orange Rockerverb - Brit high gain
    UBER_BEAST = "Uber Beast"        # Diezel VH4 - Modern metal
    CALI_STUDIO = "Cali Studio"      # California clean
    YANK_HAIR = "Yank Hair"          # Friedman BE-100 - Hard rock
    PVY_DZL = "PVY DZL"             # Peavey 5150 - 80s metal
    DZoo_Rock = "DZoo Rock"          # Dumble style - Smooth overdrive
    BMan_Clean = "BMan Clean"        # Fender Bassman - Country/blues
    Tweed_Pro = "Tweed Pro"          # Fender Tweed - Vintage crunch
    AC_Twenty = "AC Twenty"          # Vox AC15 - British chime
    Plexi_Lead = "Plexi Lead"        # Marshall Plexi - 60s rock


@dataclass
class GP5Preset:
    """Representa un preset completo de Valeton GP-5"""
    # Info
    name: str
    artist: str
    song: str
    description: str = ""
    
    # Noise Reduction
    nr_level: int = 0  # 0-30
    
    # Gate (si aplica)
    gate_threshold: int = 0
    gate_decay: int = 50
    
    # Compressor
    comp_attack: int = 5
    comp_release: int = 50
    comp_ratio: int = 4
    comp_level: int = 80
    comp_on: bool = False
    
    # Wah
    wah_on: bool = False
    wah_position: int = 50  # 0-100 (treadle position)
    
    # Drive/Overdrive
    drive_on: bool = False
    drive_type: str = "Overdrive"  # Overdrive, Distortion, Fuzz
    drive_gain: int = 50  # 0-100
    drive_tone: int = 50  # 0-100
    drive_level: int = 80  # 0-100
    
    # Amplifier
    amp_model: AmpModel = AmpModel.DARK_TWIN
    amp_gain: int = 30  # 0-100
    amp_bass: int = 50  # 0-100
    amp_mid: int = 50  # 0-100
    amp_treble: int = 50  # 0-100
    amp_presence: int = 50  # 0-100
    amp_master: int = 80  # 0-100
    
    # EQ (Post-amp)
    eq_on: bool = False
    eq_low: int = 0  # -12 to +12 dB
    eq_mid: int = 0
    eq_high: int = 0
    
    # Modulation
    mod_on: bool = False
    mod_type: str = "Chorus"  # Chorus, Phaser, Flanger, Tremolo, Vibrato
    mod_rate: int = 50  # 0-100
    mod_depth: int = 50  # 0-100
    mod_mix: int = 50  # 0-100
    
    # Delay
    delay_on: bool = False
    delay_type: str = "Digital"  # Digital, Analog, Tape, PingPong
    delay_time: int = 300  # ms
    delay_feedback: int = 30  # 0-100
    delay_mix: int = 30  # 0-100
    
    # Reverb
    reverb_on: bool = False
    reverb_type: str = "Room"  # Room, Hall, Plate, Spring
    reverb_decay: int = 50  # 0-100
    reverb_mix: int = 30  # 0-100
    
    def to_dict(self) -> Dict:
        """Convierte el preset a diccionario"""
        return {
            "name": self.name,
            "artist": self.artist,
            "song": self.song,
            "description": self.description,
            "chain": {
                "nr": self.nr_level,
                "compressor": {"on": self.comp_on, "attack": self.comp_attack, 
                              "release": self.comp_release, "ratio": self.comp_ratio,
                              "level": self.comp_level},
                "wah": {"on": self.wah_on, "position": self.wah_position},
                "drive": {"on": self.drive_on, "type": self.drive_type,
                         "gain": self.drive_gain, "tone": self.drive_tone,
                         "level": self.drive_level},
                "amp": {"model": self.amp_model.value, "gain": self.amp_gain,
                       "bass": self.amp_bass, "mid": self.amp_mid,
                       "treble": self.amp_treble, "presence": self.amp_presence,
                       "master": self.amp_master},
                "eq": {"on": self.eq_on, "low": self.eq_low, 
                      "mid": self.eq_mid, "high": self.eq_high},
                "mod": {"on": self.mod_on, "type": self.mod_type,
                       "rate": self.mod_rate, "depth": self.mod_depth,
                       "mix": self.mod_mix},
                "delay": {"on": self.delay_on, "type": self.delay_type,
                         "time": self.delay_time, "feedback": self.delay_feedback,
                         "mix": self.delay_mix},
                "reverb": {"on": self.reverb_on, "type": self.reverb_type,
                          "decay": self.reverb_decay, "mix": self.reverb_mix}
            }
        }


class ToneAnalyzer:
    """Analiza características de audio y determina parámetros de tono"""
    
    def __init__(self):
        self.features = {}
    
    def analyze(self, features: Dict) -> GP5Preset:
        """
        Analiza las características del audio y genera un preset GP-5
        
        Args:
            features: Dict con características del audio (del analyzer.py)
            
        Returns:
            GP5Preset configurado
        """
        self.features = features
        
        preset = GP5Preset(
            name=features.get("song_name", "Custom Tone"),
            artist=features.get("artist", "Unknown"),
            song=features.get("song_name", "Unknown"),
            description=""
        )
        
        # Detectar tipo de tono principal
        tone_type = self._detect_tone_type(features)
        preset.description = tone_type
        
        # Configurar amplificador basado en el análisis
        self._configure_amp(preset, features)
        
        # Configurar noise reduction
        self._configure_nr(preset, features)
        
        # Configurar drive/distorsión
        self._configure_drive(preset, features)
        
        # Configurar EQ
        self._configure_eq(preset, features)
        
        # Configurar efectos (mod, delay, reverb)
        self._configure_effects(preset, features)
        
        # Configurar compresor
        self._configure_compressor(preset, features)
        
        return preset
    
    def _detect_tone_type(self, features: Dict) -> str:
        """Detecta el tipo de tono general"""
        distortion = features.get("distortion_level", 0)
        brightness = features.get("brightness", 1000)
        dynamics = features.get("dynamic_range", 60)
        
        if distortion > 0.08:
            if brightness > 1500:
                return "High Gain Modern - Bright"
            else:
                return "High Gain - Dark/Warm"
        elif distortion > 0.04:
            return "Crunch/Drive"
        elif distortion > 0.02:
            return "Light Overdrive"
        else:
            if dynamics > 50:
                return "Clean Dynamic"
            else:
                return "Clean Compressed"
    
    def _configure_amp(self, preset: GP5Preset, features: Dict):
        """Configura el amplificador basado en características"""
        distortion = features.get("distortion_level", 0)
        brightness = features.get("brightness", 1000)
        rms = features.get("rms_energy", 0.1)
        
        # Seleccionar modelo de amp
        if distortion > 0.08:
            # High gain - Metal/Hard Rock
            if brightness > 1500:
                preset.amp_model = AmpModel.TREADPLATE  # Mesa Rectifier
            elif brightness > 1200:
                preset.amp_model = AmpModel.BRIT_800    # Marshall
            else:
                preset.amp_model = AmpModel.UBER_BEAST  # Diezel
            preset.amp_gain = min(int(distortion * 800), 85)
            
        elif distortion > 0.04:
            # Crunch - Classic Rock
            if brightness > 1300:
                preset.amp_model = AmpModel.BRIT_800
            else:
                preset.amp_model = AmpModel.BRIT_BLUES
            preset.amp_gain = min(int(distortion * 1200), 60)
            
        elif distortion > 0.02:
            # Light drive - Blues
            preset.amp_model = AmpModel.DARK_TWIN
            preset.amp_gain = min(int(distortion * 2000), 45)
            
        else:
            # Clean
            if brightness > 1200:
                preset.amp_model = AmpModel.BRIGHT_CHIME  # Vox
            else:
                preset.amp_model = AmpModel.DARK_TWIN     # Fender
            preset.amp_gain = max(20, min(int(rms * 200), 40))
        
        # Ajustar EQ del amp basado en brillo
        if brightness > 1500:
            preset.amp_treble = 65
            preset.amp_presence = 60
        elif brightness > 1000:
            preset.amp_treble = 50
            preset.amp_presence = 50
        else:
            preset.amp_treble = 40
            preset.amp_presence = 40
        
        # Ajustar bass según el grosor
        spectral_rolloff = features.get("spectral_rolloff", 2000)
        if spectral_rolloff > 3000:
            preset.amp_bass = 45
        elif spectral_rolloff > 2000:
            preset.amp_bass = 55
        else:
            preset.amp_bass = 60
    
    def _configure_nr(self, preset: GP5Preset, features: Dict):
        """Configura noise reduction"""
        distortion = features.get("distortion_level", 0)
        
        # Más distorsión = más ruido = más NR
        if distortion > 0.08:
            preset.nr_level = 25
        elif distortion > 0.04:
            preset.nr_level = 15
        elif distortion > 0.02:
            preset.nr_level = 8
        else:
            preset.nr_level = 0
    
    def _configure_drive(self, preset: GP5Preset, features: Dict):
        """Configura drive/overdrive"""
        distortion = features.get("distortion_level", 0)
        zero_crossing = features.get("zero_crossing_rate", 0.05)
        
        if distortion > 0.06:
            preset.drive_on = True
            preset.drive_type = "Distortion"
            preset.drive_gain = min(int(distortion * 1000), 70)
            preset.drive_tone = 55
            preset.drive_level = 85
        elif distortion > 0.03:
            preset.drive_on = True
            preset.drive_type = "Overdrive"
            preset.drive_gain = min(int(distortion * 1500), 55)
            preset.drive_tone = 50
            preset.drive_level = 90
        else:
            preset.drive_on = False
    
    def _configure_eq(self, preset: GP5Preset, features: Dict):
        """Configura EQ post-amp"""
        brightness = features.get("brightness", 1000)
        spectral_flatness = features.get("spectral_flatness", 0.002)
        
        # Solo activar EQ si necesita ajustes significativos
        if brightness > 1600 or brightness < 800:
            preset.eq_on = True
            if brightness > 1600:
                preset.eq_high = 3
            elif brightness < 800:
                preset.eq_high = -2
        
        # Si hay mucha saturación, reducir un poco los medios
        if spectral_flatness > 0.005:
            preset.eq_on = True
            preset.eq_mid = -1
    
    def _configure_effects(self, preset: GP5Preset, features: Dict):
        """Configura modulaciones, delay y reverb"""
        duration = features.get("duration", 200)
        rms = features.get("rms_energy", 0.1)
        
        # Delay - más común en solos o partes limpias
        if preset.amp_gain < 50:
            preset.delay_on = True
            preset.delay_type = "Digital"
            preset.delay_time = 350  # Default slapback
            preset.delay_feedback = 25
            preset.delay_mix = 20
        
        # Reverb - casi siempre presente
        preset.reverb_on = True
        
        # Tipo de reverb según el estilo
        if preset.amp_model in [AmpModel.TREADPLATE, AmpModel.UBER_BEAST]:
            preset.reverb_type = "Plate"
            preset.reverb_decay = 45
            preset.reverb_mix = 20
        elif preset.amp_model in [AmpModel.BRIGHT_CHIME, AmpModel.AC_Twenty]:
            preset.reverb_type = "Spring"
            preset.reverb_decay = 35
            preset.reverb_mix = 35
        else:
            preset.reverb_type = "Room"
            preset.reverb_decay = 40
            preset.reverb_mix = 25
        
        # Modulación - solo si detectamos vibrato/chorus en el análisis
        # Por ahora lo dejamos apagado por defecto
        preset.mod_on = False
    
    def _configure_compressor(self, preset: GP5Preset, features: Dict):
        """Configura compresor"""
        dynamic_range = features.get("dynamic_range", 60)
        rms = features.get("rms_energy", 0.1)
        
        # Si el rango dinámico es muy alto, usar compresión
        if dynamic_range > 70:
            preset.comp_on = True
            preset.comp_ratio = 6
            preset.comp_level = 85
        elif dynamic_range < 30:
            # Ya está comprimido, no añadir más
            preset.comp_on = False
        else:
            preset.comp_on = False


class PresetChainBuilder:
    """Construye cadenas de presets para canciones con múltiples secciones"""
    
    def __init__(self):
        self.presets: List[GP5Preset] = []
    
    def add_section(self, preset: GP5Preset, time_range: tuple):
        """Añade un preset para una sección específica de la canción"""
        self.presets.append({
            "preset": preset,
            "start": time_range[0],
            "end": time_range[1]
        })
    
    def get_chain_description(self) -> str:
        """Genera descripción de la cadena de presets"""
        if not self.presets:
            return "Single preset"
        
        sections = []
        for i, p in enumerate(self.presets, 1):
            sections.append(
                f"Section {i} ({p['start']}s-{p['end']}s): {p['preset'].description}"
            )
        return "\n".join(sections)
