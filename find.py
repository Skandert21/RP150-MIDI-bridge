
# codigo para encontrar los puertos de salida y entrada

import mido
mido.set_backend('mido.backends.pygame') 

print("Puertos de SALIDA detectados por PyGame (con índice):")
input_ports = mido.get_output_names()
for i, name in enumerate(input_ports):
    print(f"[{i}] -> {name}")

 
print("Puertos de ENTRADA detectados por PyGame (con índice):")
input_ports = mido.get_input_names()
for i, name in enumerate(input_ports):
    print(f"[{i}] -> {name}")