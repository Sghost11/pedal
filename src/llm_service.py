import os
import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

class KimiAnalyzer:
    def __init__(self):
        api_key = os.getenv("MOONSHOT_API_KEY")
        if not api_key:
            raise ValueError("No MOONSHOT_API_KEY found in environment")
        
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.moonshot.cn/v1",
        )

    def get_preset_for_query(self, query: str) -> dict:
        prompt = f"""
        Eres un experto en pedales de guitarra y modelado de amplificadores.
        El usuario quiere el tono para: "{query}"
        
        Basado en tu conocimiento sobre el equipamiento que usa este artista/canción,
        devuelve un JSON con los siguientes parámetros para una pedalera multiefectos Valeton GP-5:
        
        {{
            "name": "Nombre corto (max 15 chars)",
            "amp_model": <int entre 0 y 26, donde 0=Clean, 15=Rectifier, 26=AC-DC>,
            "amp_gain": <int entre 0 y 100>,
            "bass": <int entre 0 y 100>,
            "mid_treble": <int entre 0 y 100>,
            "drive_on": <int, 0 si no usa overdrive/distorsion, 33 si usa>,
            "drive_type": <int entre 0 y 13>,
            "drive_gain": <int entre 0 y 100>,
            "description": "Breve descripcion de por qué elegiste esto"
        }}
        
        SOLO devuelve código JSON válido, sin texto adicional ni formato markdown.
        """
        
        try:
            logger.info(f"Preguntando a Kimi por: {query}")
            response = self.client.chat.completions.create(
                model="moonshot-v1-8k",
                messages=[
                    {"role": "system", "content": "Eres un ingeniero de sonido. Devuelves estrictamente JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            content = response.choices[0].message.content.strip()
            # Limpiar posibles bloques markdown si kimi los pone
            if content.startswith("```json"):
                content = content[7:-3]
            elif content.startswith("```"):
                content = content[3:-3]
                
            return json.loads(content)
        except Exception as e:
            logger.error(f"Error llamando a Kimi: {e}")
            return None
