"""
Pedalera - Análisis de Audio para Guitarra
Extrae características relevantes para tonos de guitarra
"""

import logging
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class AudioFeatureExtractor:
    """Extrae características de audio relevantes para análisis de tono de guitarra"""
    
    def __init__(self):
        self.features = {}
    
    def extract_features(self, audio_path: Path, song_name: str = "", artist: str = "") -> Dict:
        """
        Extrae todas las características relevantes del audio
        
        Returns:
            Dict con características del audio
        """
        try:
            import librosa
            
            # Cargar audio
            logger.info(f"Cargando audio: {audio_path}")
            y, sr = librosa.load(str(audio_path), sr=None, mono=True)
            
            duration = librosa.get_duration(y=y, sr=sr)
            
            # === Características Espectrales ===
            
            # Spectral Centroid (brillo)
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            brightness = np.mean(spectral_centroids)
            brightness_std = np.std(spectral_centroids)
            
            # Spectral Rolloff (frecuencia donde cae el espectro)
            rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr, roll_percent=0.85)[0]
            spectral_rolloff = np.mean(rolloff)
            
            # Spectral Flatness (ruido vs tono puro)
            flatness = librosa.feature.spectral_flatness(y=y)[0]
            spectral_flatness = np.mean(flatness)
            
            # Zero Crossing Rate (distorsión/ruido)
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            zero_crossing_rate = np.mean(zcr)
            
            # RMS Energy (volumen/potencia)
            rms = librosa.feature.rms(y=y)[0]
            rms_energy = np.mean(rms)
            rms_peak = np.max(rms)
            
            # === Análisis de Dinámica ===
            
            # Rango dinámico
            db_values = 20 * np.log10(rms + 1e-10)
            dynamic_range = np.max(db_values) - np.min(db_values[db_values > -80])
            
            # === Análisis Temporal ===
            
            # Onset strength (ataque de púa)
            onset_env = librosa.onset.onset_strength(y=y, sr=sr)
            onset_strength = np.mean(onset_env)
            
            # Tempo
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            if isinstance(tempo, np.ndarray):
                tempo = tempo[0]
            
            # === MFCC (timbre) ===
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_1 = np.mean(mfccs[0])  # Brillo general
            mfcc_2 = np.mean(mfccs[1])  # Forma del espectro
            
            # === Análisis de Secciones ===
            sections = self._detect_sections(y, sr, duration)
            
            self.features = {
                "song_name": song_name,
                "artist": artist,
                "duration": duration,
                "sample_rate": sr,
                "brightness": float(brightness),
                "brightness_std": float(brightness_std),
                "spectral_rolloff": float(spectral_rolloff),
                "spectral_flatness": float(spectral_flatness),
                "zero_crossing_rate": float(zero_crossing_rate),
                "distortion_level": float(zero_crossing_rate),  # Alias
                "rms_energy": float(rms_energy),
                "rms_peak": float(rms_peak),
                "dynamic_range": float(dynamic_range),
                "onset_strength": float(onset_strength),
                "tempo": float(tempo),
                "mfcc_1": float(mfcc_1),
                "mfcc_2": float(mfcc_2),
                "sections": sections
            }
            
            logger.info(f"Características extraídas: {len(self.features)} features")
            return self.features
            
        except Exception as e:
            logger.error(f"Error extrayendo características: {e}")
            return self._default_features(song_name, artist)
    
    def _detect_sections(self, y: np.ndarray, sr: int, duration: float) -> List[Dict]:
        """
        Detecta diferentes secciones de la canción (verso, coro, etc.)
        basado en cambios en el espectro
        """
        try:
            import librosa
            
            # Dividir en segmentos de ~10 segundos
            segment_length = 10
            num_segments = int(duration / segment_length)
            
            if num_segments < 2:
                return [{"start": 0, "end": duration, "type": "Full Song"}]
            
            sections = []
            hop_length = int(segment_length * sr)
            
            for i in range(num_segments):
                start_sample = i * hop_length
                end_sample = min((i + 1) * hop_length, len(y))
                segment = y[start_sample:end_sample]
                
                if len(segment) < sr:  # Saltar segmentos muy cortos
                    continue
                
                # Analizar características del segmento
                centroids = librosa.feature.spectral_centroid(y=segment, sr=sr)[0]
                zcr = librosa.feature.zero_crossing_rate(segment)[0]
                rms = librosa.feature.rms(y=segment)[0]
                
                brightness = np.mean(centroids)
                distortion = np.mean(zcr)
                energy = np.mean(rms)
                
                # Clasificar tipo de sección
                section_type = self._classify_section(brightness, distortion, energy)
                
                sections.append({
                    "start": i * segment_length,
                    "end": min((i + 1) * segment_length, duration),
                    "type": section_type,
                    "brightness": float(brightness),
                    "distortion": float(distortion),
                    "energy": float(energy)
                })
            
            return sections
            
        except Exception as e:
            logger.error(f"Error detectando secciones: {e}")
            return [{"start": 0, "end": duration, "type": "Full Song"}]
    
    def _classify_section(self, brightness: float, distortion: float, energy: float) -> str:
        """Clasifica una sección basada en sus características"""
        if distortion > 0.08 and energy > 0.1:
            return "Heavy"
        elif distortion > 0.04:
            return "Drive"
        elif distortion > 0.02:
            return "Crunch"
        elif energy > 0.08:
            return "Clean Loud"
        else:
            return "Clean"
    
    def _default_features(self, song_name: str, artist: str) -> Dict:
        """Retorna features por defecto en caso de error"""
        return {
            "song_name": song_name,
            "artist": artist,
            "duration": 180.0,
            "sample_rate": 44100,
            "brightness": 1000.0,
            "brightness_std": 200.0,
            "spectral_rolloff": 2000.0,
            "spectral_flatness": 0.002,
            "zero_crossing_rate": 0.05,
            "distortion_level": 0.05,
            "rms_energy": 0.1,
            "rms_peak": 0.3,
            "dynamic_range": 60.0,
            "onset_strength": 2.0,
            "tempo": 120.0,
            "mfcc_1": 0.0,
            "mfcc_2": 0.0,
            "sections": [{"start": 0, "end": 180, "type": "Full Song"}]
        }
    
    def get_dominant_key(self, audio_path: Path) -> str:
        """Detecta la tonalidad dominante de la canción"""
        try:
            import librosa
            
            y, sr = librosa.load(str(audio_path))
            
            # Chromagram
            chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
            
            # Promedio temporal
            chroma_avg = np.mean(chroma, axis=1)
            
            # Notas musicales
            notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
            
            # Encontrar nota dominante
            dominant_idx = np.argmax(chroma_avg)
            return notes[dominant_idx]
            
        except Exception as e:
            logger.error(f"Error detectando tonalidad: {e}")
            return "Unknown"
    
    def detect_pickup_type(self) -> str:
        """Intenta detectar si es single coil o humbucker basado en características"""
        if not self.features:
            return "Unknown"
        
        brightness = self.features.get("brightness", 1000)
        noise = self.features.get("spectral_flatness", 0.002)
        
        # Single coils tienden a ser más brillantes y con más ruido
        if brightness > 1500 and noise > 0.003:
            return "Single Coil (Fender/Vox style)"
        elif brightness < 1200:
            return "Humbucker (Gibson style)"
        else:
            return "Mixed/Unknown"


class ToneSectionAnalyzer:
    """Analiza secciones específicas de una canción para diferentes presets"""
    
    def __init__(self, feature_extractor: AudioFeatureExtractor):
        self.extractor = feature_extractor
    
    def analyze_sections(self, audio_path: Path, sections: List[Tuple[float, float]]) -> List[Dict]:
        """
        Analiza múltiples secciones de la canción
        
        Args:
            sections: Lista de tuplas (start_time, end_time) en segundos
            
        Returns:
            Lista de features por sección
        """
        import librosa
        
        y, sr = librosa.load(str(audio_path), sr=None, mono=True)
        section_features = []
        
        for start, end in sections:
            start_sample = int(start * sr)
            end_sample = int(end * sr)
            
            segment = y[start_sample:end_sample]
            
            # Guardar segmento temporal
            temp_path = audio_path.parent / f"temp_section_{start}_{end}.wav"
            librosa.output.write_wav(str(temp_path), segment, sr)
            
            # Analizar
            features = self.extractor.extract_features(temp_path)
            features['start_time'] = start
            features['end_time'] = end
            
            section_features.append(features)
            
            # Limpiar
            temp_path.unlink(missing_ok=True)
        
        return section_features
