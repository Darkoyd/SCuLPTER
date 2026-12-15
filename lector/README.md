# Lector

Lee en vivo un programa SCuLPT armado sobre la mesa, con varias webcams, y lo manda al
simulador. Scala decide si el programa es válido.

```
camara 0 ─┐
camara 1 ─┤
camara 2 ─┼─► votacion ─► programa (estable) ─► veredicto (Scala) ─► simulador
camara 3 ─┘
```

| Archivo | Qué hace |
| --- | --- |
| `camaras.py` | Un hilo por cámara; guarda solo el último cuadro |
| `detector.py` | YOLO con 17 clases: `bloque`, `parametro`, las 13 operaciones, `conector` y `T`. Detecta los cuadros de todas las cámaras de una vez |
| `fichas.py` | Reconoce cada parámetro dibujado: con un clasificador entrenado con los recortes de cada ficha (`lector/modelos/fichas.pt`). Si no conoce el dibujo, deja un hueco |
| `lectura.py` | Cajas de una cámara → secuencia de instrucciones con candidatos |
| `votacion.py` | Alinea las lecturas recientes de todas las cámaras, vota ranura por ranura y descarta los bloques que se ven en menos de la mitad |
| `grafo.py` | Grafo de dependencias: propaga sin glitches y numera las versiones |
| `lenguaje.py` | Pregunta a Scala (el `interprete.js` del simulador) si un programa es válido |
| `servidor.py` | Sirve el simulador y le manda cada versión por websocket |

## Preparar

```bash
python3 -m pip install -r lector/requirements.txt
npm install
npm run build:simulator      # genera simulador/generado/interprete.js
```

Los modelos ya entrenados (`detector.pt` y `fichas.pt`) se descargan aparte:

```bash
mkdir -p lector/modelos
curl -L -o lector/modelos/detector.pt https://github.com/FLAGlab/SCuLPTER/releases/download/modelos-v1/detector.pt
curl -L -o lector/modelos/fichas.pt https://github.com/FLAGlab/SCuLPTER/releases/download/modelos-v1/fichas.pt
```

## Flujo de trabajo

1. **Fotos.** `python3 -m lector.herramientas.capturar --sesion s1-mesa-limpia`
   Espacio guarda una foto por cámara; `r` activa la ráfaga (una foto de cada cámara cada 1.5 s) mientras mueves las piezas.
2. **Primeras etiquetas a mano.** Unas 50 fotos en CVAT. Una caja por `bloque`, por `parametro`, por cada cara de operación (etiquetada con su nombre), por cada `conector` azul y por cada unión `T`. Crea las etiquetas en CVAT en este orden exacto, porque el número de cada clase depende de él:
   `bloque parametro PUSH POP MOV DUP CMP ? JMP NEG ADD SUB MUL DIV MOD conector T`
   Exporta como «Ultralytics YOLO Detection» en `lector/datos/dataset/`. Procura que cada operación aparezca en varias fotos y desde varias cámaras.
3. **Detector.** `python3 -m lector.herramientas.entrenar`. Queda en `lector/modelos/detector.pt`.
4. **El resto, corrigiendo en vez de dibujar.** `python3 -m lector.herramientas.prellenar --fotos lector/datos/fotos/s2-objetos` crea `s2-objetos-etiquetas.zip`; en CVAT se importa como «YOLO 1.1» sobre las mismas fotos y solo se corrigen las cajas. Se vuelve a entrenar y se repite.
5. **Fichas.** Se reconocen con el clasificador `lector/modelos/fichas.pt`. Para agregar un número o un dibujo nuevo, pon su ficha en un bloque, sola ante la cámara, y grábala:
   `python3 -m lector.herramientas.inscribir --nombre 4 --camara 1`
   El detector la encuentra y guarda 200 recortes: pulsa espacio y muévela despacio, girándola y cambiando la distancia y el ángulo. La variedad importa más que la cantidad: con 35 recortes casi iguales reconoció menos de la mitad de las fichas; con 60 variados, un 74 %. Luego entrena con todas las fichas (unos 5 minutos):
   `python3 -m lector.herramientas.entrenar_fichas`
6. **Ver los recuadros.** `python3 -m lector.herramientas.ver` muestra las 4 cámaras con cada bloque numerado en el orden de lectura y cada ficha con su nombre. Con `--fotos carpeta --salida carpeta-vista` dibuja sobre fotos guardadas.
7. **Medir la lectura.** Arma un programa en la mesa y captura una ráfaga diciendo cuál es:
   `python3 -m lector.herramientas.capturar --sesion s3-programas --programa "PUSH a 3; PUSH a 5; ADD a"`
   Cada vez que se ejecuta con `--programa` crea una subcarpeta (`p01`, `p02`…) con sus fotos y un `programa.txt`. Cambia de programa saliendo con `q` y volviendo a ejecutar. Los parámetros se escriben con el nombre de su ficha, así que deben estar inscritas. Luego:
   `python3 -m lector.herramientas.medir --sesion lector/datos/fotos/s3-programas`
   Vota juntos 15 instantes seguidos (`--ventana`) con todas sus cámaras y valida con Scala, igual que en vivo, y dice cuántos instantes salieron exactos y cuántos con las operaciones bien, junto con las lecturas equivocadas más comunes. Con `--camaras 3` mide solo esa cámara, para probar una demo con un único celular.
8. **En vivo.** `python3 -m lector --camaras 0 1 2 3`, abre http://localhost:8000 y activa «Leer desde las cámaras» en la Mesa. En cada ronda se leen las 4 cámaras juntas y se votan juntas; el programa cambia cuando se repite igual en 3 rondas seguidas. Junto al programa aparecen las 4 cámaras en vivo a la vez, con sus recuadros y el número de cada bloque en el orden de lectura. Un clic en una vista la abre en pantalla completa, otro las pasa al panel y otro las devuelve junto al programa.

## Cámaras (Logitech C270)

- Máximo 1280×720 y foco fijo: se ven nítidas desde unos 40 cm.
- A 45 cm, una cara de 15 mm mide unos 45 px. Más allá de 60 cm baja de 35 px y la lectura se vuelve frágil.
- Cada cámara cubre unos 40×23 cm a 45 cm: la zona de trabajo es de unos 35×25 cm, con una cámara en cada esquina.
- En macOS el índice de cada cámara puede cambiar al reconectarlas: revisa con `capturar` antes de cada sesión.

## Celulares

Cualquier celular sirve como cámara, junto con las webcams:

1. Instala en el celular una app que transmita la cámara por wifi. En Android, IP Webcam: pulsa «Iniciar servidor» y anota la IP que muestra abajo, por ejemplo `192.168.1.20`.
2. Conecta el celular a la misma red wifi que el Mac.
3. Agrégalo de una de dos formas:
   - **Desde la interfaz**, con el lector ya en marcha: en la Mesa, con «Leer desde las cámaras» activo, escribe la IP en el campo del panel Cámaras y pulsa «Agregar». Entra en la votación desde la siguiente ronda, sin reiniciar nada.
   - **Al arrancar**, junto a los índices de las webcams: `python3 -m lector --camaras 0 1 192.168.1.20`. Lo mismo vale para `capturar`, `ver` e `inscribir --camara`.

- Basta con la IP: se completa como `http://IP:8080/video`, la dirección de IP Webcam. Con otro puerto se escribe `IP:puerto` (DroidCam usa `IP:4747`). También se acepta la URL completa, incluido RTSP.
- Un iPhone con Continuity Camera aparece como una cámara más del Mac, con su índice. `ffmpeg -f avfoundation -list_devices true -i ""` lista los índices.
- Si el celular no responde en 5 s, el lector avisa en vez de quedarse esperando. Si se corta el wifi después, la cámara se vuelve a conectar sola.
- Las fotos y las vistas llevan la IP del celular como nombre (`0000_cam192.168.1.20.jpg`).
- Cada celular es una cámara más en la votación. Se votan juntas las lecturas de los últimos `--memoria` segundos (8 por defecto), porque el detector suele fallar en una pieza distinta según el ángulo: conviene girar el programa o mover el celular. Con más memoria la lectura es más estable y tarda más en seguir los cambios. `--minimo 2` pide que coincidan al menos dos lecturas.

## Alcance

Cadenas de bloques con `JMP` y `?`. Las uniones en T y los ciclos físicos quedan para después.

## Pruebas

```bash
python3 -m pytest lector/tests
```
