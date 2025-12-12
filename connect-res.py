import mido
import time

# --- CONFIGURACIÓN DE PUERTOS Y BACKEND --- 
#--- si usas loopMIDI entonces sabes cual es el nombre del puerto al que enviarás todo, en caso de que sea
# programa u otro nombre de puerto debes cambiar el OUTPUT_PORT_NAME
# En el repo hay un script para obtener los nombres y los indices de los puertos para que lo puedas llenar más fácil en caso de que no lo tengas ---
OUTPUT_PORT_NAME = 'loopMIDI Port'  
RP150_INPUT_INDEX = 0               
RP150_OUTPUT_INDEX = 2              
BACKEND = 'mido.backends.pygame'  

# --- MÓDULO DE VALORES CLAVE ---
# --- Estos son los valores que uso, cuando cambio un preset envia un valor diferente dentro de un syshex y con eso puedes disparar el cambio del program change, creo que podrias modificar
# hasta hacer un control change con los parametros que quieras
# en el repo hay un script que te permite ver mejor los valores que te mencioné, si sabes de syshex sabrás como cambiarlo ---

PC_CONTROL_VALUE_DEFAULT = 122
CONTROL_MAPPING = {
    3: 120, # 54 creo 
    2: 121, #  
    27: 4, # preset 28
    26: 3, # preset 27
    25: 2, 
    24: 1, 
    23: 0, # preset 24
}

# IDs de Procedimiento SysEx que indican notificación de cambio (pedal presionado)
PROCEDURE_ID_07 = 0x07          
PROCEDURE_ID_70 = 0x70          

# --- COMANDOS DE HANDSHAKE Y LIBERACIÓN ---
#--- whoami---
CM_ACTIVATION_SYSEX_DATA = (0x00, 0x00, 0x10, 0x7F, 0x7F, 0x7F, 0x01, 0x00, 0x00, 0x00, 0x00, 0x6E)
#--- pedir configuración del pedal
REQUEST_CONFIG_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x08, 0x47)
# Comando de Activación/Escritura (HOST -> PEDAL), Checksum 0x35
SET_GUI_MODE_ON_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x41, 0x00, 0x30, 0x0A, 0x00, 0x01, 0x35)
# --- pedir los valores globables
REQUEST_GLOBAL_PARAMS_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x10, 0x5F)
# Comando de liberación/estado especial
REQUEST_RUN_COMMAND_DATA = (0x00, 0x00, 0x10, 0x00, 0x5E, 0x01, 0x2A, 0x00, 0x04, 0x00, 0x61)


# --- FUNCIÓN DE ESPERA DE RESPUESTA SYSEX ---
def wait_for_sysex_response(midi_in_port, procedure_id, timeout=3.0, silent=False):
  
    start_time = time.time()
    
 
    DISCARD_IDS = [0x11, 0x41, 0x7E] 
    
    if not silent:
        print(f"----------- Esperando SysEx 0x{procedure_id:02x}...")
    
    while time.time() - start_time < timeout:
        for msg in midi_in_port.iter_pending():
            if msg.type == 'sysex':
                if len(msg.data) > 6:
                    current_id = msg.data[6]
                    
                    if current_id == procedure_id:
                        if not silent:
                            print(f"    <- Recibido SysEx de respuesta esperado: 0x{procedure_id:02x}")
                        return True
                    
                    # Descartar mensajes de volcado de datos SILENCIOSAMENTE.
                    if current_id in DISCARD_IDS:
                        continue 

        time.sleep(0.01)
        
    if not silent:
        print(f" XXX TIEMPO AGOTADO: No se recibió la respuesta SysEx 0x{procedure_id:02x} XXX")
    return False


# --- FUNCIÓN DE DECODIFICACIÓN DEL CONTROL 0x70 ---
def decode_rp150_control_value(data_bytes):
    """Decodifica el valor (Value LSB) de un mensaje SysEx 0x70/0x07."""
    if len(data_bytes) < 11:
        return None
    control_value = data_bytes[10] 
    return control_value


# --- Función Principal: Bridge MIDI con Mapeo Centralizado ---
def run_midi_bridge():
    midi_in = None
    midi_out_to_pedal = None
    midi_out_to_loop = None
    
    try:
        mido.set_backend(BACKEND)
    except:
        pass

    try:
        # --- Apertura de Puertos ---
        input_names = mido.get_input_names()
        output_names = mido.get_output_names()
        
        if RP150_INPUT_INDEX >= len(input_names) or RP150_OUTPUT_INDEX >= len(output_names):
            raise IndexError("El índice de puerto configurado excede el número de puertos disponibles.")
            
        rp150_input_name = input_names[RP150_INPUT_INDEX]
        rp150_output_name = output_names[RP150_OUTPUT_INDEX]
        
        if OUTPUT_PORT_NAME not in output_names:
            print(f"\n ERROR CRÍTICO: El puerto de salida '{OUTPUT_PORT_NAME}' no está disponible.")
            return

        midi_in = mido.open_input(rp150_input_name)
        midi_out_to_pedal = mido.open_output(rp150_output_name)
        midi_out_to_loop = mido.open_output(OUTPUT_PORT_NAME)

        print(f" Conectado a Entrada: [{RP150_INPUT_INDEX}] {midi_in.name}")
        print(f" Conectado a Salida RP150: [{RP150_OUTPUT_INDEX}] {midi_out_to_pedal.name}")
        print(f" Conectado a Salida LoopMIDI: {midi_out_to_loop.name}")
        print("-" * 40)


        # --- Handshake y Activación  
        print(f"--- INICIANDO HANDSHAKE RÁPIDO (Solo Activación de Notificaciones) ---")
        
        # A. 0x01: SOLICITUD DE IDENTIFICACIÓN (WhoAmI)
        msg_cm = mido.Message('sysex', data=CM_ACTIVATION_SYSEX_DATA)
        print("    -> Enviando WhoAmI (0x01) x2")
        midi_out_to_pedal.send(msg_cm); time.sleep(0.05)
        midi_out_to_pedal.send(msg_cm); time.sleep(0.5)
        if not wait_for_sysex_response(midi_in, 0x02, timeout=2.0):
            print("Advertencia: No se recibió respuesta 0x02. Intentando continuar.")

        # B. 0x08: SOLICITUD DE CONFIGURACIÓN (Lectura)
        msg_rcd = mido.Message('sysex', data=REQUEST_CONFIG_DATA)  
        print("    -> Enviando Request Device Config (0x08)")
        midi_out_to_pedal.send(msg_rcd); time.sleep(0.1)
        wait_for_sysex_response(midi_in, 0x09, timeout=3.0) 
        
        # C. 0x10: SOLICITUD DE PARÁMETROS GLOBALES (Volcado 0x11)
        msg_init_global = mido.Message('sysex', data=REQUEST_GLOBAL_PARAMS_DATA)
        print("    -> Enviando Request Global Params (0x10)")
        midi_out_to_pedal.send(msg_init_global); time.sleep(0.1)
        wait_for_sysex_response(midi_in, 0x11, timeout=3.0) 

        # D. 0x41: COMANDO DE ACTIVACIÓN DEL MODO GUI (CRÍTICO)
        msg_set_gui = mido.Message('sysex', data=SET_GUI_MODE_ON_DATA)
        print("    -> Enviando Set GUI Mode On (0x41) con Checksum 0x35")
        midi_out_to_pedal.send(msg_set_gui); time.sleep(0.5) 

        # E. 0x2A: COMANDO DE LIBERACIÓN CRÍTICO 
        msg_init_run = mido.Message('sysex', data=REQUEST_RUN_COMMAND_DATA)  
        print("    -> Enviando Comando CRÍTICO de Liberación (0x2A)")
        midi_out_to_pedal.send(msg_init_run) 
        time.sleep(1.0) 
        
        print("-" * 40)
        print(f"Handshake COMPLETADO. Pruebe los pedales.")
        print("Presiona Ctrl+C para detener.")
        print("-" * 40)

        # --- Bucle Principal de Escucha y Traducción ---
        while True:
            for msg in midi_in.iter_pending():
                is_sysex_notification = False
                trigger_type = None
                pc_value_to_send = PC_CONTROL_VALUE_DEFAULT

                # --- PROCESAMIENTO DE MENSAJES SYSEX ---
                if msg.type == 'sysex':
                    procedure_id = None
                    if len(msg.data) > 6:
                        procedure_id = msg.data[6]
                    
                    if procedure_id in [PROCEDURE_ID_07, PROCEDURE_ID_70]:
                        is_sysex_notification = True
                        trigger_type = f'SysEx 0x{procedure_id:02x}'
                        control_value = decode_rp150_control_value(msg.data)
                        
                        if control_value in CONTROL_MAPPING:
                            pc_value_to_send = CONTROL_MAPPING[control_value]
                            print(f"<-  CONTROL 0x{procedure_id:02x}. Valor {control_value}. PC mapeado a: {pc_value_to_send}")
                        else:
                            pc_value_to_send = PC_CONTROL_VALUE_DEFAULT
                            print(f"<-  CONTROL 0x{procedure_id:02x}. Valor {control_value}. Dispara PC por defecto: {PC_CONTROL_VALUE_DEFAULT}")

                # --- PROCESAMIENTO DE MENSAJES ESTÁNDAR ---
                is_standard_message = msg.type in ['program_change', 'control_change']
                if is_standard_message:
                    trigger_type = 'MIDI Estándar' 
                    print(f"<-  Mensaje estándar ({msg.type}) detectado. Dispara PC por defecto: {PC_CONTROL_VALUE_DEFAULT}")

                
                # --- LÓGICA DE DISPARO ---
                if is_sysex_notification or is_standard_message:
                    pc_msg = mido.Message('program_change', program=pc_value_to_send, channel=0)
                    
                    try:
                        midi_out_to_loop.send(pc_msg)
                        
                        print(f"***  PC DISPARADO ({trigger_type})  ***")
                        print(f"  Program Change Enviado: {pc_value_to_send} a {OUTPUT_PORT_NAME}")
                        print("-" * 30)
                        
                    except Exception as send_e:
                        print(f"XXX ERROR AL ENVIAR PC al loopMIDI: {send_e}.")
                        
            time.sleep(0.001)

    except IndexError:
        print(f"\n XXX ERROR: El índice de puerto no es válido. Revisa RP150_INPUT_INDEX y RP150_OUTPUT_INDEX.")
    except Exception as e:
        print(f"\n XXX Error/Cierre: {e}")
        
    finally:
        if 'midi_in' in locals() and midi_in: midi_in.close()
        if 'midi_out_to_pedal' in locals() and midi_out_to_pedal: midi_out_to_pedal.close()
        if 'midi_out_to_loop' in locals() and midi_out_to_loop: midi_out_to_loop.close()
        print("\nPuertos MIDI cerrados. Script finalizado.")

if __name__ == '__main__':
    run_midi_bridge()