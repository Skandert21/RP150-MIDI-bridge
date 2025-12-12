# RP150-MIDI-bridge
 
Proyecto Python que actúa como un puente MIDI para la pedalera DigiTech RP150, permitiendo que envíe mensajes de **Program Change (PC)** a un DAW o plugin.

El pedal RP150 solo envía mensajes MIDI SysEx cuando se presionan sus interruptores de pedal. Este script replica el "handshake" del software X-Edit para forzar al pedal a entrar en modo "editor", haciendo que comience a emitir notificaciones SysEx legibles  que el script luego traduce a comandos MIDI PC estándar.
 
---

## ----- Requisitos -----

* **Python 3.x**
* **Librería Mido** ('pip install mido')
* **Librería de Backend MIDI** (Recomendado: 'pip install pygame', *rtmidi me dio muchos problemas*)
* **Software de Puerto MIDI Virtual** (Necesario para Windows/macOS):
    * [LoopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (Recomendado para Windows)
    * (O la funcionalidad de Puerto IAC en macOS)

---

## Configuración

### 1. Preparación del Puerto Virtual (Loopback)

1.  Abre LoopMIDI (o tu software de loopback).
2.  Crea un puerto llamado loopMIDI Port (o el nombre que definas en el script). Este será el puerto que tu DAW/software escuchará.

### 2. Configuración del Script ('connect-res.py')

Asegúrate de editar las constantes al inicio del script:
 
# --- CONFIGURACIÓN DE PUERTOS ---
# El nombre del puerto virtual que tu DAW/plugin escuchará
OUTPUT_PORT_NAME = 'loopMIDI Port'  
# Índice de entrada MIDI del DigiTech RP150
RP150_INPUT_INDEX = 0               
# Índice de salida MIDI del DigiTech RP150
RP150_OUTPUT_INDEX = 2    
 
---
 Dejé dos archivos que ayudarán a configurar mejor el connect-res.py, el primero es el find.py que ayudará a encontrar los nombres y el índice de los puertos activos, el segundo es debbug.py que muestra todos los sysEx cuando se inicie la comunicación,
 con eso puedes saber los valores que necesitas para modificar el mapa de presets/PC que necesitas para configurar correctamente tus 'disparos', recomiendo aprender como funciona el sysEx.
