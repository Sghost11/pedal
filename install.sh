#!/bin/bash
# Script de instalación para Pedalera - GP-5 Tone Builder

set -e

echo "🎸 Instalando Pedalera para Valeton GP-5..."

# Verificar Python
python3 --version || (echo "❌ Python 3 no está instalado" && exit 1)

# Crear entorno virtual
echo "📦 Creando entorno virtual..."
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
echo "📥 Instalando dependencias..."
pip install --upgrade pip
pip install -r requirements.txt

# Instalar ffmpeg (necesario para audio)
echo "🔧 Verificando ffmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "⚠️  ffmpeg no encontrado. Instalando..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get update
        sudo apt-get install -y ffmpeg
    elif command -v brew &> /dev/null; then
        brew install ffmpeg
    else
        echo "❌ No se pudo instalar ffmpeg automáticamente."
        echo "Por favor instala ffmpeg manualmente: https://ffmpeg.org/download.html"
        exit 1
    fi
fi

# Copiar archivo de configuración
echo "⚙️  Configurando..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Archivo .env creado. Edítalo con tu token de Telegram."
fi

echo ""
echo "✅ Instalación completada!"
echo ""
echo "🎸 Pedalera - Generador de presets para Valeton GP-5"
echo ""
echo "Pasos siguientes:"
echo "1. Edita el archivo .env y añade tu TELEGRAM_BOT_TOKEN"
echo "2. Activa el entorno: source venv/bin/activate"
echo "3. Inicia el bot: python bot/main.py"
echo ""
