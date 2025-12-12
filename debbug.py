import mido
import time

# --- CONFIGURACIÓN DE PUERTOS Y BACKEND ---
OUTPUT_PORT_NAME = 'loopMIDI Port'  
RP150_INPUT_INDEX = 0             
RP150_OUTPUT_INDEX = 2            
BACKEND = 'mido.backends.pygame'  
#  IDs para referencia 
PROCEDURE_ID_PRESET_CHANGE = 0x2D 
PROCEDURE_ID_07 = 0x07            
PROCEDURE_ID_70 = 0x70            


# --- COMANDOS DE HANDSHAKE---
CM_ACTIVATION_SYSEX_DATA = (0x00, 0x00, 0x10, 0x7F, 0x7F, 0x7F, 0x01, 0x00, 0x00, 0x00, 0x00, 0x6E) 
REQUEST_GLOBAL_PARAMS_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x10, 0x5F) 
REQUEST_RUN_COMMAND_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x2A, 0x00, 0x04, 0x00, 0x61) 


# --- Puente MIDI ---
def run_midi_bridge():
    midi_in = None
    midi_out_to_pedal = None # Necesitamos este para el handshake
    
    try:
        mido.set_backend(BACKEND)
    except:
        pass

    try:
        # 1. Apertura de Puertos
        rp150_input_name = mido.get_input_names()[RP150_INPUT_INDEX]
        rp150_output_name = mido.get_output_names()[RP150_OUTPUT_INDEX]
        
        midi_in = mido.open_input(rp150_input_name)
        midi_out_to_pedal = mido.open_output(rp150_output_name)
        
        # 2. Handshake y Activación
        print("-" * 40)
        print("INICIANDO SECUENCIA DE ACTIVACIÓN CM...")
        
        msg_cm = mido.Message('sysex', data=CM_ACTIVATION_SYSEX_DATA)
        midi_out_to_pedal.send(msg_cm); time.sleep(0.05)
        midi_out_to_pedal.send(msg_cm); time.sleep(1.0)

        msg_init_global = mido.Message('sysex', data=REQUEST_GLOBAL_PARAMS_DATA)
        midi_out_to_pedal.send(msg_init_global) 
        
        print("    Handshake: Esperando 5.0 segundos para volcado de datos...")
        time.sleep(5.0) 

        msg_init_run = mido.Message('sysex', data=REQUEST_RUN_COMMAND_DATA)
        midi_out_to_pedal.send(msg_init_run) 
        time.sleep(1.0) 
        
        print("-" * 40)
        print(f" MODO CAPTURA ACTIVO. Escuchando en: {midi_in.name}")
        print("Presiona Ctrl+C para detener.")
        print("-" * 40)
        
        # 3. Bucle Principal de Escucha y Captura
        while True:
            # Usamos iter_pending para vaciar el búfer tan rápido como sea posible
            for msg in midi_in.iter_pending():
                
                # Solo nos interesan los SysEx para esta prueba
                if msg.type == 'sysex':
                    
                    procedure_id = None
                    if len(msg.data) > 6:
                        procedure_id = msg.data[6]
                    
                    if procedure_id is not None:
                         # IMPRIMIR TODOS LOS SysEx
                        print(f"[{time.time():.4f}] ->  SysEx RECIBIDO. ID: 0x{procedure_id:02x}. Hex: {msg.hex()}")
                    else:
                        print(f"[{time.time():.4f}] ->  SysEx CORTO. Hex: {msg.hex()}")
 
            time.sleep(0) 

    except IndexError:
        print(f"\n ERROR: El índice de puerto no es válido.")
    except Exception as e:
        print(f"\n Error/Cierre: {e}")
        
    finally:
        if 'midi_in' in locals() and midi_in: midi_in.close()
        if 'midi_out_to_pedal' in locals() and midi_out_to_pedal: midi_out_to_pedal.close()
        print("\nPuertos MIDI cerrados. Script finalizado.")

if __name__ == '__main__':
    run_midi_bridge()