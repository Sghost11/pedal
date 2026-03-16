"""
Pedalera - Bot de Telegram
Interfaz principal del usuario para generar presets GP-5
"""

import os
import logging
import asyncio
import uuid
from pathlib import Path
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# Importar módulos locales
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from audio import AudioProcessor
from analyzer import AudioFeatureExtractor
from gp5_mapper import ToneAnalyzer
from renderer import PresetRenderer, TextRenderer

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Cargar variables de entorno
load_dotenv()


class PedaleraBot:
    """Bot de Telegram para Pedalera - Generador de presets GP-5"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN no está configurado")
        
        self.audio_processor = AudioProcessor(
            temp_path=os.getenv('DOWNLOAD_PATH', './temp'),
            output_path=os.getenv('OUTPUT_PATH', './output')
        )
        self.feature_extractor = AudioFeatureExtractor()
        self.tone_analyzer = ToneAnalyzer()
        
        # Renderer
        try:
            self.renderer = PresetRenderer()
            self.use_images = True
        except ImportError:
            logger.warning("Pillow no instalado, usando texto plano")
            self.renderer = TextRenderer()
            self.use_images = False
        
        # Diccionario para seguimiento de jobs
        self.active_jobs = {}
    
    def run(self):
        """Inicia el bot"""
        application = Application.builder().token(self.token).build()
        
        # Handlers
        application.add_handler(CommandHandler("start", self.cmd_start))
        application.add_handler(CommandHandler("help", self.cmd_help))
        application.add_handler(CommandHandler("status", self.cmd_status))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        logger.info("Bot iniciado")
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /start"""
        welcome_text = """
🎸 **¡Bienvenido a Pedalera!**

Soy un bot que analiza canciones de YouTube y genera presets para tu **Valeton GP-5**.

**Cómo usar:**
1. Envíame un link de YouTube con guitarra
2. Analizo el tono del audio
3. Te envío los parámetros para tu pedalera

**Comandos:**
/help - Ver ayuda
/status - Estado del sistema

⚠️ **Nota:** El proceso puede tardar 2-5 minutos.
        """
        
        await update.message.reply_text(welcome_text, parse_mode='Markdown')
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /help"""
        help_text = """
🎸 **Ayuda de Pedalera**

**Pasos para usar:**
1. Busca una canción en YouTube
2. Copia el link del video
3. Envíamelo por aquí
4. Espera el análisis

**¿Qué analiza?**
- Tipo de distorsión (Clean, Crunch, High Gain)
- Brillo/EQ de la guitarra
- Nivel de compresión
- Efectos (Delay, Reverb)

**Salida:**
- Parámetros específicos para Valeton GP-5
- Modelo de amplificador recomendado
- Settings de NR, Drive, EQ
- Delay/Reverb sugeridos

**Tip:** Mejor con canciones donde la guitarra sea prominente.
        """
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /status"""
        deps = []
        
        # Verificar dependencias
        try:
            import subprocess
            result = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True)
            deps.append(f"✅ yt-dlp: {result.stdout.strip()}")
        except:
            deps.append("❌ yt-dlp: No instalado")
        
        try:
            import librosa
            deps.append("✅ librosa: Instalado")
        except:
            deps.append("❌ librosa: No instalado")
        
        try:
            from PIL import Image
            deps.append("✅ Pillow: Instalado (imágenes)")
        except:
            deps.append("⚠️ Pillow: No instalado (modo texto)")
        
        status_text = f"""
📊 **Estado del Sistema**

**Dependencias:**
{chr(10).join(deps)}

**Jobs activos:** {len(self.active_jobs)}
**Modo imagen:** {'Sí' if self.use_images else 'No'}
        """
        
        await update.message.reply_text(status_text, parse_mode='Markdown')
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Procesa mensajes de texto (links de YouTube)"""
        text = update.message.text.strip()
        chat_id = update.effective_chat.id
        
        # Verificar si es un link de YouTube
        if not self._is_youtube_url(text):
            await update.message.reply_text(
                "⚠️ Por favor envía un link válido de YouTube.\n\n"
                "Ejemplo: `https://www.youtube.com/watch?v=...`",
                parse_mode='Markdown'
            )
            return
        
        # Generar ID de job
        job_id = str(uuid.uuid4())[:8]
        
        # Mensaje inicial
        processing_msg = await update.message.reply_text(
            f"🎸 **Procesando...**\n\n"
            f"🆔 Job ID: `{job_id}`\n"
            f"⏳ Paso 1/4: Descargando audio...",
            parse_mode='Markdown'
        )
        
        # Guardar job
        self.active_jobs[job_id] = {
            'chat_id': chat_id,
            'url': text,
            'message_id': processing_msg.message_id,
            'status': 'downloading'
        }
        
        # Procesar en background
        asyncio.create_task(
            self._process_youtube(job_id, text, update, processing_msg)
        )
    
    async def _process_youtube(self, job_id: str, url: str, update: Update, message):
        """Procesa el video de YouTube en background"""
        try:
            # Paso 1: Descargar audio
            await self._update_status(message, job_id, 1, "Descargando audio...")
            audio_path = await self.audio_processor.download_youtube(url, job_id)
            
            if not audio_path:
                await message.edit_text(
                    f"❌ **Error en Job {job_id}**\n\n"
                    f"No se pudo descargar el audio.\n"
                    f"Verifica que el link sea válido y público.",
                    parse_mode='Markdown'
                )
                del self.active_jobs[job_id]
                return
            
            # Paso 2: Extraer stem de guitarra
            await self._update_status(message, job_id, 2, "Separando guitarra...")
            guitar_path = await self.audio_processor.extract_guitar_stem(audio_path, job_id)
            
            # Paso 3: Analizar audio
            await self._update_status(message, job_id, 3, "Analizando tono...")
            
            # Extraer features
            features = self.feature_extractor.extract_features(
                guitar_path,
                song_name=f"Track_{job_id}",
                artist="YouTube"
            )
            
            # Analizar y generar preset
            preset = self.tone_analyzer.analyze(features)
            
            # Paso 4: Generar output
            await self._update_status(message, job_id, 4, "Generando preset...")
            
            # Generar imagen o texto
            if self.use_images:
                output_file = Path(os.getenv('OUTPUT_PATH', './output')) / f"pedalera_{job_id}.png"
                buffer = self.renderer.render_preset(preset, features, output_file)
                
                # Enviar imagen
                await message.delete()
                await update.message.reply_photo(
                    photo=buffer,
                    caption=f"🎸 **Preset GP-5 generado**\n\n"
                            f"🆔 Job: `{job_id}`\n"
                            f"📝 {preset.description}\n"
                            f"🎵 Amp: {preset.amp_model.value}\n\n"
                            f"Source: {url}",
                    parse_mode='Markdown'
                )
            else:
                # Modo texto
                text_output = self.renderer.render_preset(preset, features)
                
                await message.delete()
                await update.message.reply_text(
                    f"🎸 **Preset GP-5 generado**\n\n"
                    f"🆔 Job: `{job_id}`\n"
                    f"```\n{text_output[:3500]}\n```\n\n"
                    f"Source: {url}",
                    parse_mode='Markdown'
                )
            
            # Limpiar
            self.audio_processor.cleanup(job_id)
            
            if output_file.exists():
                output_file.unlink(missing_ok=True)
            
            del self.active_jobs[job_id]
            
        except Exception as e:
            logger.error(f"Error procesando job {job_id}: {e}")
            await message.edit_text(
                f"❌ **Error en Job {job_id}**\n\n"
                f"Ocurrió un error inesperado.\n"
                f"Detalles: {str(e)[:100]}",
                parse_mode='Markdown'
            )
            self.audio_processor.cleanup(job_id)
            del self.active_jobs[job_id]
    
    async def _update_status(self, message, job_id: str, step: int, text: str):
        """Actualiza el mensaje de estado"""
        steps = ["⏳", "⏳", "⏳", "⏳"]
        for i in range(step):
            steps[i] = "✅"
        steps[step - 1] = "🔄"
        
        status_text = (
            f"🎸 **Procesando...**\n\n"
            f"🆔 Job ID: `{job_id}`\n\n"
            f"{steps[0]} Descargar audio\n"
            f"{steps[1]} Separar guitarra\n"
            f"{steps[2]} Analizar tono\n"
            f"{steps[3]} Generar preset\n\n"
            f"🔄 *{text}*"
        )
        
        await message.edit_text(status_text, parse_mode='Markdown')
    
    def _is_youtube_url(self, text: str) -> bool:
        """Verifica si el texto es un link de YouTube"""
        import re
        youtube_regex = r'(https?://)?(www\.)?(youtube|youtu|youtube-nocookie)\.(com|be)/(watch\?v=|embed/|v/|.+\?v=)?([^\u0026=%\?]{11})'
        return bool(re.match(youtube_regex, text))


def main():
    """Función principal"""
    bot = PedaleraBot()
    bot.run()


if __name__ == '__main__':
    main()
