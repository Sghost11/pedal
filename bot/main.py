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
from prst_generator import PRSTGenerator, GP5Preset
from llm_service import KimiAnalyzer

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
        
        self.temp_path = Path(os.getenv('DOWNLOAD_PATH', './temp'))
        self.output_path = Path(os.getenv('OUTPUT_PATH', './output'))
        
        self.audio_processor = AudioProcessor(
            temp_path=self.temp_path,
            output_path=self.output_path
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
        
        # Generador de archivos .prst para Valeton GP-5
        self.prst_generator = PRSTGenerator()
        
        # Analizador de texto con LLM (Kimi)
        self.kimi = KimiAnalyzer()
        
        # Diccionario para seguimiento de jobs
        self.active_jobs = {}
    
    def run(self):
        """Inicia el bot"""
        application = Application.builder().token(self.token).build()
        
        # Handlers
        application.add_handler(CommandHandler("start", self.cmd_start))
        application.add_handler(CommandHandler("help", self.cmd_help))
        application.add_handler(CommandHandler("status", self.cmd_status))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        application.add_handler(MessageHandler(filters.AUDIO | filters.VOICE | filters.Document.AUDIO, self.handle_audio))
        
        logger.info("Bot iniciado")
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /start"""
        welcome_text = """
🎸 **¡Bienvenido a Pedalera!**

Soy un bot que analiza canciones de YouTube y genera presets para tu **Valeton GP-5**.

**Cómo usar:**
1. Envíame un link de YouTube con guitarra o un archivo de audio
2. Analizo el tono del audio con Demucs AI
3. Te envío:
   - 🖼️ Imagen con los parámetros
   - 📱 Archivo .prst para importar en la app Valeton Suite

**Comandos:**
/help - Ver ayuda
/status - Estado del sistema

⚠️ **Nota:** El proceso puede tardar 2-5 minutos por la separación de stems.
        """
        
        await update.message.reply_text(welcome_text, parse_mode='Markdown')
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /help"""
        help_text = """
🎸 **Ayuda de Pedalera**

**Pasos para usar:**
1. Busca una canción en YouTube o prepara un archivo MP3/WAV
2. Envíame el link o el archivo de audio
3. Espera el análisis con Demucs AI

**¿Qué analiza?**
- Tipo de distorsión (Clean, Crunch, High Gain)
- Brillo/EQ de la guitarra
- Nivel de compresión
- Efectos (Delay, Reverb)

**Salida:**
- 🖼️ Imagen con parámetros Valeton GP-5
- 📱 Archivo .prst listo para importar en la app
- Modelo de amplificador recomendado
- Settings de NR, Drive, EQ, Delay/Reverb

**Tip:** Mejor con canciones donde la guitarra sea prominente.

**Importante:** Para usar el archivo .prst, abre la app Valeton Suite y ve a Import/Export.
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
            
            # Paso 4: Generar output (imagen + archivo .prst)
            await self._update_status(message, job_id, 4, "Generando preset...")
            
            # Generar imagen
            if self.use_images:
                output_file = Path(os.getenv('OUTPUT_PATH', './output')) / f"pedalera_{job_id}.png"
                buffer = self.renderer.render_preset(preset, features, output_file)
                
                # Generar archivo .prst con valores del análisis
                # Extraer valores del preset analizado
                amp_gain = 50
                drive_on = False
                
                # Intentar extraer valores del preset
                if hasattr(preset, 'drive_params') and preset.drive_params:
                    amp_gain = preset.drive_params.get('Gain', 50)
                    drive_on = amp_gain > 60
                
                if hasattr(preset, 'eq_params') and preset.eq_params:
                    bass = preset.eq_params.get('Bass', 50)
                    mid = preset.eq_params.get('Mid', 50)
                    treble = preset.eq_params.get('Treble', 50)
                    presence = preset.eq_params.get('Presence', 50)
                else:
                    bass = mid = treble = presence = 50
                
                # Mapear amp model
                amp_model_map = {
                    'Clean': 5, 'Twin': 0, 'Tweed': 1, 'Brit': 10,
                    'AC30': 7, 'Plexi': 11, 'Marshall': 12, 'Rectifier': 15,
                    'High Gain': 16, 'Metal': 16
                }
                amp_model = 10  # Default Brit 800
                for key, val in amp_model_map.items():
                    if key.lower() in str(preset.amp_model).lower():
                        amp_model = val
                        break
                
                prst_preset = GP5Preset(
                    name=f"Pedalera_{job_id[:6]}",
                    slot=50,
                    amp_model=amp_model,
                    amp_gain=amp_gain,
                    bass=bass,
                    mid_treble=mid,
                    drive_on=33 if drive_on else 0,
                    drive_type=1 if drive_on else 0,
                    drive_gain=amp_gain if drive_on else 0,
                    master_volume=160,
                    presence=presence,
                    reverb=0
                )
                prst_path = self.output_path / f"pedalera_{job_id}.prst"
                self.prst_generator.generate_from_analysis(prst_preset, prst_path)
                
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
                
                # Enviar archivo .prst
                if prst_path.exists():
                    with open(prst_path, 'rb') as f:
                        await update.message.reply_document(
                            document=f,
                            filename=f"pedalera_{job_id}.prst",
                            caption=f"📱 Archivo para Valeton GP-5\n\nImporta este archivo en la app Valeton Suite"
                        )
                    prst_path.unlink(missing_ok=True)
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
    


    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Procesa mensajes de texto para generar presets con IA"""
        query = update.message.text
        
        message = await update.message.reply_text(
            f"🎸 Consultando a la IA por el tono de: *{query}*...\n\n"
            "⏳ Dame un par de segundos.",
            parse_mode='Markdown'
        )
        
        try:
            # Consultar a Kimi
            loop = asyncio.get_event_loop()
            preset_data = await loop.run_in_executor(None, self.kimi.get_preset_for_query, query)
            
            if not preset_data:
                await message.edit_text("❌ No pude obtener los parámetros de la IA. Intenta con otro artista o canción.")
                return
                
            # Construir objeto GP5Preset
            prst_preset = GP5Preset(
                name=preset_data.get('name', 'AI Preset')[:15],
                slot=60,
                amp_model=preset_data.get('amp_model', 0),
                amp_gain=preset_data.get('amp_gain', 50),
                bass=preset_data.get('bass', 50),
                mid_treble=preset_data.get('mid_treble', 50),
                drive_on=preset_data.get('drive_on', 0),
                drive_type=preset_data.get('drive_type', 0),
                drive_gain=preset_data.get('drive_gain', 0)
            )
            
            job_id = str(uuid.uuid4())[:8]
            prst_path = self.output_path / f"kimi_{job_id}.prst"
            self.prst_generator.generate_from_analysis(prst_preset, prst_path)
            
            desc = preset_data.get('description', '')
            
            response_text = (
                f"✅ **¡Preset generado con IA!**\n\n"
                f"🎸 *{query}*\n\n"
                f"📝 *Análisis de Kimi:*\n"
                f"{desc}\n\n"
                f"⚙️ *Parámetros básicos:*\n"
                f"• Amp Model: {prst_preset.amp_model} (Gain: {prst_preset.amp_gain})\n"
                f"• EQ: Bass {prst_preset.bass} | Mid/Treble {prst_preset.mid_treble}\n"
                f"• Drive: {'Sí' if prst_preset.drive_on else 'No'} (Tipo {prst_preset.drive_type}, Gain {prst_preset.drive_gain})\n\n"
                f"👇 Descarga el archivo e impórtalo en Valeton Suite."
            )
            
            await message.edit_text(response_text, parse_mode='Markdown')
            
            if prst_path.exists():
                with open(prst_path, 'rb') as f:
                    await update.message.reply_document(
                        document=f,
                        filename=f"{prst_preset.name.replace(' ', '_')}.prst",
                        caption="📱 Importar en Valeton Suite"
                    )
                prst_path.unlink(missing_ok=True)
                
        except Exception as e:
            logger.error(f"Error procesando texto: {e}")
            await message.edit_text("❌ Hubo un error al generar el preset.")

    async def handle_audio(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Procesa archivos de audio subidos directamente"""
        chat_id = update.effective_chat.id
        
        # Determinar tipo de archivo
        if update.message.audio:
            audio_file = update.message.audio
            file_name = audio_file.file_name or f"audio_{audio_file.file_id}.mp3"
        elif update.message.voice:
            audio_file = update.message.voice
            file_name = f"voice_{audio_file.file_id}.ogg"
        elif update.message.document:
            audio_file = update.message.document
            file_name = audio_file.file_name or f"doc_{audio_file.file_id}"
        else:
            await update.message.reply_text("❌ Formato no reconocido")
            return
        
        # Verificar formato
        if not any(file_name.lower().endswith(ext) for ext in ['.mp3', '.wav', '.ogg', '.m4a', '.flac']):
            await update.message.reply_text(
                "⚠️ Formato no soportado\n\n"
                "Envía archivos: MP3, WAV, OGG, M4A, FLAC"
            )
            return
        
        job_id = str(uuid.uuid4())[:8]
        
        # Escapar nombre de archivo para Markdown
        safe_file_name = file_name[:30].replace('_', '\\_').replace('*', '\\*').replace('`', '\\`')
        
        # Mensaje inicial
        processing_msg = await update.message.reply_text(
            f"🎸 Procesando audio...\n\n"
            f"🆔 Job ID: {job_id}\n"
            f"📁 Archivo: {safe_file_name}...\n"
            f"⏳ Paso 1/3: Descargando archivo..."
        )
        
        self.active_jobs[job_id] = {
            'chat_id': chat_id,
            'file_name': file_name,
            'message_id': processing_msg.message_id,
            'status': 'downloading'
        }
        
        # Procesar en background
        asyncio.create_task(
            self._process_audio_file(job_id, audio_file, file_name, update, processing_msg)
        )
    
    async def _process_audio_file(self, job_id: str, audio_file, file_name: str, update: Update, message):
        """Procesa el archivo de audio en background"""
        try:
            # Paso 1: Descargar archivo
            await self._update_status_audio(message, job_id, 1, "Descargando archivo...")
            
            file_obj = await audio_file.get_file()
            audio_path = self.temp_path / f"{job_id}_{file_name}"
            await file_obj.download_to_drive(str(audio_path))
            
            if not audio_path.exists():
                await message.edit_text(f"❌ Error en Job {job_id}\n\nNo se pudo descargar el archivo.")
                del self.active_jobs[job_id]
                return
            
            logger.info(f"Archivo descargado: {audio_path}")
            
            # Paso 2: Extraer stem de guitarra
            await self._update_status_audio(message, job_id, 2, "Separando guitarra con Demucs...")
            guitar_path = await self.audio_processor.extract_guitar_stem(audio_path, job_id)
            
            # Paso 3: Analizar audio
            await self._update_status_audio(message, job_id, 3, "Analizando tono...")
            
            features = self.feature_extractor.extract_features(
                guitar_path,
                song_name=file_name[:50],
                artist="Audio Upload"
            )
            
            preset = self.tone_analyzer.analyze(features)
            
            # Generar output (imagen + archivo .prst)
            await message.edit_text(f"🎸 Generando preset GP-5...\n\n🆔 Job ID: {job_id}")
            
            # Generar imagen
            if self.use_images:
                output_file = Path(os.getenv('OUTPUT_PATH', './output')) / f"pedalera_{job_id}.png"
                buffer = self.renderer.render_preset(preset, features, output_file)
                
                # Generar archivo .prst
                amp_gain = preset.drive_params.get('Gain', 50) if hasattr(preset, 'drive_params') and preset.drive_params else 50
                drive_on = amp_gain > 60
                
                if hasattr(preset, 'eq_params') and preset.eq_params:
                    bass = preset.eq_params.get('Bass', 50)
                    mid = preset.eq_params.get('Mid', 50)
                    treble = preset.eq_params.get('Treble', 50)
                    presence = preset.eq_params.get('Presence', 50)
                else:
                    bass = mid = treble = presence = 50
                
                # Mapear amp model
                amp_model_map = {
                    'Clean': 5, 'Twin': 0, 'Tweed': 1, 'Brit': 10,
                    'AC30': 7, 'Plexi': 11, 'Marshall': 12, 'Rectifier': 15,
                    'High Gain': 16, 'Metal': 16
                }
                amp_model = 10
                for key, val in amp_model_map.items():
                    if key.lower() in str(preset.amp_model).lower():
                        amp_model = val
                        break
                
                prst_preset = GP5Preset(
                    name=f"Pedalera_{job_id[:6]}",
                    slot=50,
                    amp_model=amp_model,
                    amp_gain=amp_gain,
                    bass=bass,
                    mid_treble=mid,
                    drive_on=33 if drive_on else 0,
                    drive_type=1 if drive_on else 0,
                    drive_gain=amp_gain if drive_on else 0,
                    master_volume=160,
                    presence=presence,
                    reverb=0
                )
                prst_path = self.output_path / f"pedalera_{job_id}.prst"
                self.prst_generator.generate_from_analysis(prst_preset, prst_path)
                
                await message.delete()
                safe_name = file_name[:40].replace('_', ' ').replace('*', ' ').replace('`', ' ')
                
                # Enviar imagen
                await update.message.reply_photo(
                    photo=buffer,
                    caption=f"🎸 Preset GP-5 generado\n\n🆔 Job: {job_id}\n📝 {preset.description}\n🎵 Amp: {preset.amp_model.value}\n\n📁 Archivo: {safe_name}"
                )
                
                # Enviar archivo .prst si existe
                if prst_path.exists():
                    with open(prst_path, 'rb') as f:
                        await update.message.reply_document(
                            document=f,
                            filename=f"pedalera_{job_id}.prst",
                            caption=f"📱 Archivo para Valeton GP-5\n\nImporta este archivo en la app Valeton Suite"
                        )
                    prst_path.unlink(missing_ok=True)
            else:
                text_output = self.renderer.render_preset(preset, features)
                await message.delete()
                await update.message.reply_text(f"🎸 Preset GP-5 generado\n\n🆔 Job: {job_id}\n{text_output[:3000]}")
            
            # Limpiar
            self.audio_processor.cleanup(job_id)
            del self.active_jobs[job_id]
            
        except Exception as e:
            logger.error(f"Error procesando audio {job_id}: {e}")
            await message.edit_text(f"❌ Error en Job {job_id}\n\nOcurrió un error: {str(e)[:100]}")
            self.audio_processor.cleanup(job_id)
            del self.active_jobs[job_id]
    
    async def _update_status_audio(self, message, job_id: str, step: int, text: str):
        """Actualiza el mensaje de estado para archivos de audio"""
        steps = ["⏳", "⏳", "⏳"]
        for i in range(step):
            steps[i] = "✅"
        steps[step - 1] = "🔄"
        
        status_text = (
            f"🎸 Procesando audio...\n\n"
            f"🆔 Job ID: {job_id}\n\n"
            f"{steps[0]} Descargar archivo\n"
            f"{steps[1]} Separar guitarra (Demucs)\n"
            f"{steps[2]} Analizar tono\n\n"
            f"🔄 {text}"
        )
        
        await message.edit_text(status_text)


def main():
    """Función principal"""
    bot = PedaleraBot()
    bot.run()


if __name__ == '__main__':
    main()
