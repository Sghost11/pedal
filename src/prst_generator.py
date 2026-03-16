#!/usr/bin/env python3
"""
Generador de presets Valeton GP-5 (.prst)
Con mapeo completo de parámetros basado en análisis de presets reales
"""

import struct
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

@dataclass
class GP5Preset:
    """Configuración de un preset Valeton GP-5"""
    name: str
    slot: int = 63  # 0-99
    
    # Amplificador (0x0087)
    amp_model: int = 0  # 0=Dark Twin, 1=Brit 800, 15=Recto, 26=AC-DC, etc.
    
    # Gain del amplificador (0x008f)
    amp_gain: int = 50  # 0-100
    
    # Bass (0x0093)
    bass: int = 50  # 0-100
    
    # Mid/Treble (0x0097)
    mid_treble: int = 53  # 50-55 típico
    
    # Drive On/Type (0x009b) - 0=Off, 17+=On
    drive_on: int = 0  # 0=Off, 17=Drive, 21=Dist, 33=Lead
    
    # Drive Type (0x009f) - Tipo de drive/distorsión
    drive_type: int = 1  # 0-13
    
    # Drive Gain (0x00a3)
    drive_gain: int = 10  # 1-16
    
    # Master Volume (0x00d1)
    master_volume: int = 160  # 0-240 (0xa0 = 100%)
    
    # Presence (0x00d5)
    presence: int = 72  # 0-162 (0x48 = valor neutral)
    
    # Reverb (0x00d9) - 0=Off, 112=Room, 128=Hall
    reverb: int = 0  # 0=Off, 112=On


class PRSTGenerator:
    """Genera archivos .prst compatibles con Valeton GP-5"""
    
    # Template base del preset de John Mayer (neutral, buen punto de partida)
    TEMPLATE = bytes([
        0x47, 0x50, 0x2d, 0x35, 0x00, 0x00, 0x00, 0x00,  # GP-5....
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x01, 0x00, 0x3f, 0xff, 0xff, 0xff,  # ....?...
        0xff, 0x4e, 0x65, 0x77, 0x50, 0x72, 0x65, 0x73,  # .NewPres (nombre placeholder)
        0x65, 0x74, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # et......
        0x00, 0xff, 0x00, 0x10, 0x00, 0x01, 0x00, 0x04,  # ........
        0x00, 0x01, 0x00, 0x00, 0x00, 0x02, 0x00, 0x04,  # ........
        0x00, 0x0a, 0x45, 0x4d, 0x51, 0x00, 0x00, 0x10,  # ..EMQ...
        0x00, 0x01, 0x10, 0x04, 0x00, 0x0a, 0x00, 0x00,  # ........
        0x00, 0x02, 0x10, 0x04, 0x00, 0x08, 0x00, 0x00,  # ........
        0x00, 0x01, 0x00, 0x10, 0x00, 0x01, 0x20, 0x04,  # ...... .
        0x00, 0x32, 0x00, 0x00, 0x00, 0x02, 0x20, 0x04,  # .2......
        0x00, 0x78, 0x00, 0x00, 0x00, 0x02, 0x00, 0x86,  # .x......
        0x01, 0x01, 0x30, 0x04, 0x00, 0xa0, 0x00, 0x00,  # ..0..... (0x006e = 0xa0)
        0x00, 0x02, 0x30, 0x0a, 0x00, 0x00, 0x01, 0x02,  # ..0.....
        0x09, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x03,  # ........
        0x30, 0x28, 0x00, 0x1b, 0x00, 0x00, 0x00, 0x00,  # 0(......
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x03, 0x04,  # ........
        0x00, 0x00, 0x07, 0x01, 0x00, 0x10, 0x0a, 0x35,  # .......5
        0x00, 0x00, 0x01, 0x21, 0x00, 0x00, 0x04, 0x01,  # ...!....
        0x00, 0x00, 0x0b, 0x01, 0x00, 0x00, 0x0c, 0x00,  # ........
        0x00, 0x00, 0x0f, 0x04, 0x30, 0x40, 0x01, 0x00,  # ....0@..
        0x00, 0xa0, 0x41, 0x00, 0x00, 0x00, 0x00, 0x00,  # ..A.....
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x41, 0x00, 0x00, 0x48, 0x42, 0x00,  # ..A..HB.
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # ........
        0x00, 0x00, 0x4c, 0x42, 0x00, 0x00, 0x8c, 0x42,  # .LB...B.
        0x00, 0x00, 0xf8, 0x41, 0x00, 0x00, 0x00, 0x00,  # ...A....
    ])
    
    def generate(self, preset: GP5Preset, output_path: str):
        """Genera un archivo .prst con parámetros mapeados"""
        # Cargar template base
        data = bytearray(507)
        
        # Copiar template inicial
        template_len = len(self.TEMPLATE)
        data[:template_len] = self.TEMPLATE
        
        # Rellenar el resto con ceros
        for i in range(template_len, 507):
            data[i] = 0x00
        
        # Escribir Header
        data[0:4] = b'GP-5'
        
        # Versión
        data[0x10] = 0x00
        data[0x11] = 0x01
        data[0x12] = preset.slot
        
        # Slot number @ 0x14
        data[0x14] = preset.slot
        
        # Nombre @ 0x19 (máx 16 chars, null-terminated)
        name_bytes = preset.name.encode('utf-8')[:15]
        for i in range(16):
            data[0x19 + i] = 0x00
        data[0x19:0x19 + len(name_bytes)] = name_bytes
        
        # MAPEO DE PARÁMETROS (basado en análisis)
        
        # Amp Model @ 0x87
        data[0x87] = preset.amp_model
        
        # Amp Gain @ 0x8f
        data[0x8f] = preset.amp_gain
        
        # Bass @ 0x93
        data[0x93] = preset.bass
        
        # Mid/Treble @ 0x97
        data[0x97] = preset.mid_treble
        
        # Drive On @ 0x9b
        data[0x9b] = preset.drive_on
        
        # Drive Type @ 0x9f
        data[0x9f] = preset.drive_type
        
        # Drive Gain @ 0xa3
        data[0xa3] = preset.drive_gain
        
        # Master Volume @ 0xd1 (2 bytes?)
        data[0xd1] = preset.master_volume
        
        # Presence @ 0xd5
        data[0xd5] = preset.presence
        
        # Reverb @ 0xd9
        data[0xd9] = preset.reverb
        
        # Guardar
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            f.write(data)
        
        return output_path
    
    def generate_from_analysis(self, preset: GP5Preset, output_path: str, 
                                template_path: Optional[str] = None):
        """
        Genera un preset usando un template real y modificando solo los parámetros conocidos.
        Más confiable que generar desde cero.
        """
        if template_path is None:
            # Usar preset de John Mayer como base
            template_path = "/root/openclaw/kimi/downloads/19cf6bb8-d822-8925-8000-000046439638_63-JohnMayer.txt"
        
        with open(template_path, 'rb') as f:
            data = bytearray(f.read())
        
        # Modificar slot
        data[0x14] = preset.slot
        
        # Modificar nombre
        name_bytes = preset.name.encode('utf-8')[:15]
        for i in range(16):
            data[0x19 + i] = 0x00
        data[0x19:0x19 + len(name_bytes)] = name_bytes
        
        # Modificar parámetros de audio
        data[0x87] = preset.amp_model
        data[0x8f] = preset.amp_gain
        data[0x93] = preset.bass
        data[0x97] = preset.mid_treble
        data[0x9b] = preset.drive_on
        data[0x9f] = preset.drive_type
        data[0xa3] = preset.drive_gain
        data[0xd1] = preset.master_volume
        data[0xd5] = preset.presence
        data[0xd9] = preset.reverb
        
        # Guardar
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f:
            f.write(data)
        
        return output_path


def main():
    """Demo del generador"""
    gen = PRSTGenerator()
    
    # Ejemplo: Preset High Gain tipo AC/DC
    preset = GP5Preset(
        name="PedaleraRock",
        slot=50,
        amp_model=26,  # AC-DC
        amp_gain=53,
        bass=34,
        mid_treble=53,
        drive_on=21,  # Distorsión
        drive_type=13,
        drive_gain=1,
        master_volume=152,
        presence=0,
        reverb=128
    )
    
    output = gen.generate_from_analysis(
        preset, 
        "/root/.openclaw/workspace/pedalera/output/pedalera_rock.prst"
    )
    
    print(f"✅ Preset generado: {output}")
    print(f"   Nombre: {preset.name}")
    print(f"   Slot: {preset.slot}")
    print(f"   Amp Model: {preset.amp_model}")
    print(f"   Amp Gain: {preset.amp_gain}")
    print(f"\n📋 Para usar:")
    print(f"   1. Copia el archivo a tu teléfono")
    print(f"   2. Abre la app Valeton Suite")
    print(f"   3. Ve a Import/Export y selecciona el archivo")

if __name__ == "__main__":
    main()
