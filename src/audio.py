"""
Pedalera - Core Audio Processing
Maneja descarga de YouTube y extracción de audio
"""

import os
import asyncio
import subprocess
from pathlib import Path
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class AudioProcessor:
    """Procesa audio desde YouTube"""
    
    def __init__(self, temp_path: str = "./temp", output_path: str = "./output"):
        self.temp_path = Path(temp_path)
        self.output_path = Path(output_path)
        self.temp_path.mkdir(exist_ok=True)
        self.output_path.mkdir(exist_ok=True)
    
    async def download_youtube(self, url: str, job_id: str) -> Optional[Path]:
        """
        Descarga audio de YouTube usando yt-dlp
        
        Args:
            url: URL de YouTube
            job_id: ID único del trabajo
            
        Returns:
            Path al archivo de audio descargado
        """
        output_file = self.temp_path / f"{job_id}_raw.%(ext)s"
        
        cmd = [
            "yt-dlp",
            "-x",  # Extract audio
            "--audio-format", "wav",
            "--audio-quality", "0",  # Best quality
            "-o", str(output_file),
            url
        ]
        
        try:
            logger.info(f"Descargando audio de {url}")
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"Error descargando: {stderr.decode()}")
                return None
            
            # Buscar el archivo generado
            wav_file = self.temp_path / f"{job_id}_raw.wav"
            if wav_file.exists():
                logger.info(f"Audio descargado: {wav_file}")
                return wav_file
            else:
                # Buscar con otra extensión
                files = list(self.temp_path.glob(f"{job_id}_raw.*"))
                if files:
                    return files[0]
                return None
                
        except Exception as e:
            logger.error(f"Excepción descargando: {e}")
            return None
    
    async def extract_guitar_stem(self, audio_path: Path, job_id: str) -> Optional[Path]:
        """
        Separa el stem de guitarra del audio usando Demucs
        
        Args:
            audio_path: Path al archivo de audio
            job_id: ID único del trabajo
            
        Returns:
            Path al stem de guitarra o audio original si falla
        """
        output_dir = self.temp_path / f"{job_id}_stems"
        output_dir.mkdir(exist_ok=True)
        
        cmd = [
            "python3", "-m", "demucs.separate",
            "--out", str(output_dir),
            "--filename", "{stem}.{ext}",
            "-n", "htdemucs",  # Modelo por defecto
            "--two-stems", "other",  # Solo nos interesa el stem 'other' (guitarra)
            str(audio_path)
        ]
        
        try:
            logger.info(f"Separando stems con Demucs para {audio_path}")
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Timeout de 10 minutos para demucs (puede ser lento en CPU)
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=600
                )
            except asyncio.TimeoutError:
                process.kill()
                logger.warning("Timeout separando stems, usando audio original")
                return audio_path
            
            if process.returncode != 0:
                logger.error(f"Error separando stems: {stderr.decode()[:200]}")
                return audio_path
            
            # Demucs genera: drums, bass, other, vocals
            # La guitarra suele estar en "other"
            # Buscar en subdirectorio htdemucs
            guitar_stem = output_dir / "htdemucs" / "other.wav"
            if not guitar_stem.exists():
                # Fallback a estructura antigua
                guitar_stem = output_dir / "other.wav"
            
            if guitar_stem.exists():
                logger.info(f"✅ Stem de guitarra extraído: {guitar_stem}")
                return guitar_stem
            else:
                logger.warning("No se pudo separar guitarra, usando audio original")
                return audio_path
                
        except Exception as e:
            logger.error(f"Excepción separando stems: {e}")
            return audio_path  # Fallback a audio original
    
    async def get_audio_info(self, audio_path: Path) -> dict:
        """
        Obtiene información del audio (duración, sample rate, etc.)
        
        Returns:
            Dict con información del audio
        """
        try:
            import librosa
            
            y, sr = librosa.load(str(audio_path), sr=None, mono=True)
            duration = librosa.get_duration(y=y, sr=sr)
            
            return {
                "duration": duration,
                "sample_rate": sr,
                "channels": 1,  # Mono
                "total_samples": len(y)
            }
        except Exception as e:
            logger.error(f"Error obteniendo info de audio: {e}")
            return {"duration": 0, "sample_rate": 44100, "channels": 1}
    
    def cleanup(self, job_id: str):
        """Limpia archivos temporales de un job"""
        try:
            # Eliminar archivos del job
            for file in self.temp_path.glob(f"{job_id}*"):
                if file.is_file():
                    file.unlink()
                elif file.is_dir():
                    import shutil
                    shutil.rmtree(file)
            logger.info(f"Cleanup completado para job {job_id}")
        except Exception as e:
            logger.error(f"Error en cleanup: {e}")
