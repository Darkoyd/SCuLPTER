import { Montaje, OPERACIONES, parametroDesdeTexto } from './montaje.mjs';
import { ordenarMontaje, unirArticulado } from './conexiones.mjs';

export const TRAZOS = {
  espiral: [[[.52, .5], [.62, .44], [.66, .56], [.56, .66], [.4, .62], [.34, .42], [.48, .26], [.7, .3], [.8, .52]]],
  triangulo: [[[.5, .2], [.8, .76], [.2, .76], [.5, .2]]],
  cuadrado: [[[.26, .26], [.74, .26], [.74, .74], [.26, .74], [.26, .26]]],
  barras: [[[.3, .24], [.3, .76]], [[.5, .24], [.5, .76]], [[.7, .24], [.7, .76]]],
  arco: [[[.22, .68], [.3, .38], [.5, .26], [.7, .38], [.78, .68]]],
  cruz: [[[.28, .28], [.72, .72]], [[.72, .28], [.28, .72]]],
  rombo: [[[.5, .22], [.78, .5], [.5, .78], [.22, .5], [.5, .22]]],
  onda: [[[.18, .5], [.34, .32], [.5, .5], [.66, .68], [.82, .5]]],
  gota: [[[.5, .22], [.72, .54], [.6, .74], [.4, .74], [.28, .54], [.5, .22]]],
  raya: [[[.24, .5], [.76, .5]]],
};

const SERPENTINA = Array.from({ length: 216 }, (_, i) => {
  if (i % 30 < 27) return 0;
  return Math.floor(i / 30) % 2 ? -60 : 60;
});

export const EJEMPLOS = [
  { nombre: 'Sumar dos valores', categoria: 'Aritmética', descripcion: 'Apila 3 y 5; ADD deja un único 8.', codigo: 'PUSH a 3\nPUSH a 5\nADD a', esperado: { a: [8] } },
  { nombre: 'Mover entre pilas', categoria: 'Pilas', descripcion: 'Duplica un valor y mueve la copia de b hacia a.', codigo: 'PUSH a 3\nPUSH b 5\nDUP b\nMOV a b', esperado: { a: [5, 3], b: [5] } },
  { nombre: 'Etiquetas propias', categoria: 'Parámetros', descripcion: 'Una estrella también puede identificar una pila.', codigo: 'PUSH ★ 7\nDUP ★\nADD ★', esperado: { sculpt_label_2605: [14] } },
  { nombre: 'Decidir con una condición', categoria: 'Control', descripcion: '? consume el negativo y omite PUSH b 99.', codigo: 'PUSH a -1\n? a\nPUSH b 99\nPUSH c 7', esperado: { a: [], c: [7] } },
  { nombre: 'Saltar una instrucción', categoria: 'Control', descripcion: 'JMP 2 avanza dos posiciones desde el salto.', codigo: 'PUSH a 1\nJMP 2\nPUSH a 99\nPUSH a 2', esperado: { a: [2, 1] } },
  { nombre: 'Cuenta regresiva', categoria: 'Bucle', descripcion: 'Resta uno y duplica el resultado para evaluarlo; un negativo permite salir del ciclo.', codigo: 'PUSH a 3\nSUB a 1\nDUP a\n? a\nJMP -3', forma: 'Herradura', giros: [0, 45, 45, 45, 45], esperado: { a: [-1] } },
  { nombre: 'El valor vacío', categoria: 'Valores', descripcion: 'Dividir por cero produce #, representado por nil en el texto.', codigo: 'PUSH a 2\nDIV a 0', esperado: { a: [null] } },
  { nombre: 'Un error con historia', categoria: 'Diagnóstico', descripcion: 'Sumar sobre # detiene la ejecución y conserva el paso anterior.', codigo: 'PUSH a nil\nADD a 2', esperado: { a: [null] }, error: true },
  { nombre: 'Acumulador en arco', categoria: 'Bucle y dos pilas', descripcion: 'Suma 4 + 3 + 2 + 1 + 0. El contador conserva su valor mediante DUP y sale al volverse negativo.', codigo: 'PUSH suma 0\nPUSH n 4\nDUP n\nMOV suma n\nADD suma\nSUB n 1\nDUP n\n? n\nJMP -6', forma: 'Arco', giros: [0, 22, 22, 22, 22, 22, 22, 22, 22], esperado: { suma: [10], n: [-1] } },
  { nombre: 'Dos pilas en zigzag', categoria: 'Aritmética y transferencia', descripcion: 'Calcula 6 × 2, conserva una copia, divide otra entre 3 y suma 5 al resultado original.', codigo: 'PUSH a 6\nPUSH a 2\nMUL a\nDUP a\nMOV b a\nDIV b 3\nADD a 5', forma: 'Zigzag', giros: [0, 45, -45, -45, 45, 45, -45, -45], esperado: { a: [17], b: [4] } },
  {
    nombre: 'Sucesión de Fibonacci', categoria: 'Bucle con dibujos',
    descripcion: 'Cinco pilas dibujadas a mano. Cada vuelta guarda un término en la espiral y desplaza la pareja con una pila auxiliar. Termina en 74 pasos y deja los seis primeros términos.',
    codigo: 'PUSH a 0\nPUSH b 1\nPUSH n 5\nDUP a\nMOV fib a\nDUP b\nMOV a b\nADD a\nMOV tmp a\nMOV a b\nMOV b tmp\nSUB n 1\nDUP n\n? n\nJMP -11',
    forma: 'Espiral', giros: [0, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24],
    dibujos: { fib: 'espiral', a: 'triangulo', b: 'cuadrado', n: 'barras', tmp: 'arco' },
    esperado: { fib: [5, 3, 2, 1, 1, 0], n: [-1], a: [8], tmp: [], b: [13] },
  },
  {
    nombre: 'El mayor de dos', categoria: 'Decisión con dibujos',
    descripcion: 'Guarda una copia de cada valor, resta para conocer el signo y usa ? con dos JMP para quedarse solo con el mayor. La rama que no se toma nunca se ejecuta.',
    codigo: 'PUSH x 7\nPUSH y 4\nDUP x\nDUP y\nMOV t y\nMOV t x\nSUB t\n? t\nJMP 3\nMOV mayor y\nJMP 2\nMOV mayor x',
    forma: 'Bifurcación', giros: [0, 0, 0, 0, 30, 30, 0, 0, -30, -30, 0, 0],
    dibujos: { x: 'cruz', y: 'rombo', t: 'onda', mayor: 'triangulo' },
    esperado: { x: [], y: [4], t: [], mayor: [7] },
  },
  {
    nombre: 'Rastro de un valor vacío', categoria: 'Diagnóstico con dibujos',
    descripcion: 'Cinco pasos antes del fallo. La división por cero deja #, la copia lo propaga y la suma final detiene la ejecución. Sirve para recorrer hacia atrás y ver dónde apareció el #.',
    codigo: 'PUSH serie 0\nPUSH serie 12\nDIV serie\nDUP serie\nMOV registro serie\nADD serie 1',
    forma: 'Codo', giros: [0, 0, 0, 40, 0, 0],
    dibujos: { serie: 'gota', registro: 'raya' },
    esperado: { serie: [null], registro: [null] }, error: true,
  },
  { nombre: 'Sumar y multiplicar', categoria: 'Para empezar', descripcion: 'Calcula (4 + 7) × 3 y deja 33 en circle.', codigo: 'PUSH circle 4\nPUSH circle 7\nADD circle\nMUL circle 3', esperado: { circle: [33] } },
  { nombre: 'Valor absoluto', categoria: 'Para empezar', descripcion: 'Vuelve positivo un número y deja 8 en x. Prueba también con un número positivo.', codigo: 'PUSH x -8\nDUP x\nCMP x 0\n? x\nJMP 2\nNEG x', esperado: { x: [8] } },
  { nombre: 'El mayor de dos con CMP', categoria: 'Para empezar', descripcion: 'Compara a y b con CMP y pone el mayor, 12, en max.', codigo: 'PUSH a 7\nPUSH b 12\nDUP a\nMOV t a\nDUP b\nMOV t b\nCMP t\n? t\nJMP 3\nMOV max a\nJMP 2\nMOV max b', esperado: { a: [7], b: [], t: [], max: [12] } },
  { nombre: 'Cuenta hasta cero', categoria: 'Para empezar', descripcion: 'Cuenta n hacia atrás hasta 0. El SUB n 1 extra está porque ? toma el cero como un sí.', codigo: 'PUSH n 3\nSUB n 1\nDUP n\nSUB n 1\n? n\nJMP -4', esperado: { n: [0] } },
  { nombre: 'Factorial', categoria: 'Para empezar', descripcion: 'Calcula 5! = 5 × 4 × 3 × 2 × 1 y deja 120 en result.', codigo: 'PUSH n 5\nPUSH result 1\nDUP n\nMOV result n\nMUL result\nSUB n 1\nDUP n\nSUB n 1\n? n\nJMP -7', esperado: { n: [0], result: [120] } },
  { nombre: 'Invertir una pila', categoria: 'Para empezar', descripcion: 'Mueve cada valor de input a output, lo que invierte su orden.', codigo: 'PUSH input 1\nPUSH input 2\nPUSH input 3\nDUP input\nCMP input nil\n? input\nJMP 3\nMOV output input\nJMP -5', esperado: { input: [], output: [1, 2, 3] } },
  { nombre: 'Suma de 1 a 10', categoria: 'Clásicos', descripcion: 'Suma los números del 1 al 10 y deja 55 en total.', codigo: 'PUSH counter 0\nPUSH total 0\nADD counter 1\nDUP counter\nMOV total counter\nADD total\nDUP counter\nCMP counter 10\n? counter\nJMP 2\nJMP -8', esperado: { counter: [10], total: [55] } },
  { nombre: 'Cuadrados', categoria: 'Clásicos', descripcion: 'Eleva al cuadrado cada número de input y los deja en output.', codigo: 'PUSH input 4\nPUSH input 3\nPUSH input 2\nDUP input\nCMP input nil\n? input\nJMP 5\nDUP input\nMUL input\nMOV output input\nJMP -7', esperado: { input: [], output: [16, 9, 4] } },
  { nombre: 'Pares e impares', categoria: 'Clásicos', descripcion: 'Separa input en dos pilas: even recibe 8 y 2, odd recibe 7 y 5.', codigo: 'PUSH input 8\nPUSH input 5\nPUSH input 2\nPUSH input 7\nDUP input\nCMP input nil\n? input\nJMP 10\nDUP input\nMOD input 2\nNEG input\n? input\nJMP 3\nMOV odd input\nJMP -10\nMOV even input\nJMP -12', esperado: { input: [], odd: [5, 7], even: [8, 2] } },
  { nombre: 'Fibonacci sin fin', categoria: 'Clásicos', descripcion: 'Llena circle con la sucesión de Fibonacci sin detenerse. Avanza tantos pasos como quieras.', codigo: 'PUSH hexagon 0\nPUSH circle 0\nPUSH circle 1\nPUSH triangle 1\nDUP triangle\nDUP hexagon\nMOV trapezoid hexagon\nMOV trapezoid triangle\nADD trapezoid\nPOP hexagon\nMOV hexagon triangle\nDUP trapezoid\nMOV circle trapezoid\nMOV triangle trapezoid\nJMP -10', sinFin: true },
  { nombre: 'Ordenamiento por inserción', categoria: 'Clásicos', descripcion: 'Ordena input en sorted, con el menor abajo.', codigo: `PUSH input 5
PUSH input 1
PUSH input 4
PUSH input 2
PUSH input 4
PUSH input -3
DUP input
CMP input nil
? input
JMP 17
MOV hold input
DUP sorted
CMP sorted nil
? sorted
JMP 10
DUP sorted
MOV pair sorted
DUP hold
MOV pair hold
CMP pair
? pair
JMP 3
MOV input sorted
JMP -12
MOV sorted hold
JMP -19`, esperado: { input: [], hold: [], sorted: [5, 4, 4, 2, 1, -3], pair: [] } },
  { nombre: 'Heapsort', categoria: 'Desafío', descripcion: 'El programa más largo: 216 bloques y unos 1.600 pasos. Simula un arreglo con dos pilas, high y low, y usa JMP ret para volver de una subrutina.', codigo: `PUSH high -3
PUSH high 4
PUSH high 2
PUSH high 4
PUSH high 1
PUSH high 5
PUSH size 0
DUP high
CMP high nil
? high
JMP 4
MOV low high
ADD size 1
JMP -6
DUP size
MOV start size
DUP start
MOD start 2
SUB start
NEG start
DIV start 2
DUP start
MOV t start
SUB t 1
? t
JMP 2
JMP 7
DUP start
MOV i start
PUSH ret -184
JMP 59
SUB start 1
JMP -11
POP start
DUP size
MOV t size
SUB t 2
? t
JMP 2
JMP 36
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP high
MOV carry high
DUP size
MOV k size
SUB k 1
DUP k
SUB k 1
? k
JMP 2
JMP 4
MOV low high
SUB k 1
JMP -7
POP k
MOV x high
MOV high carry
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
POP high
MOV high x
SUB size 1
PUSH i 1
PUSH ret -141
JMP 16
JMP -40
POP size
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP high
CMP high nil
? high
JMP 3
MOV result high
JMP -5
JMP 128
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP i
MOV k i
SUB k 1
DUP k
SUB k 1
? k
JMP 2
JMP 4
MOV low high
SUB k 1
JMP -7
POP k
DUP high
MOV v high
DUP i
MOV c i
MUL c 2
DUP c
MOV t c
DUP size
MOV t size
SUB t
? t
JMP 2
JMP 93
DUP c
MOV t c
DUP size
MOV t size
SUB t
SUB t 1
? t
JMP 2
JMP 31
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP c
MOV k c
SUB k 1
DUP k
SUB k 1
? k
JMP 2
JMP 4
MOV low high
SUB k 1
JMP -7
POP k
DUP high
MOV t high
MOV low high
DUP high
MOV t high
MOV high low
CMP t
SUB t 1
? t
JMP 2
JMP 2
ADD c 1
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP c
MOV k c
SUB k 1
DUP k
SUB k 1
? k
JMP 2
JMP 4
MOV low high
SUB k 1
JMP -7
POP k
DUP v
MOV t v
DUP high
MOV t high
CMP t
SUB t 1
? t
JMP 2
JMP 27
MOV carry high
DUP v
MOV high v
DUP low
CMP low nil
? low
JMP 3
MOV high low
JMP -5
DUP i
MOV k i
SUB k 1
DUP k
SUB k 1
? k
JMP 2
JMP 4
MOV low high
SUB k 1
JMP -7
POP k
POP high
MOV high carry
POP i
MOV i c
JMP -102
POP c
POP v
POP i
JMP ret`, forma: 'Zigzag', giros: SERPENTINA, esperado: { x: [], size: [], ret: [], t: [], result: [5, 4, 4, 2, 1, -3], i: [], v: [], low: [], c: [], start: [], k: [], high: [], carry: [] } },
];

export function montajeDesdeInstrucciones(instrucciones, { dibujos = {}, giros = [] } = {}) {
  const montaje = new Montaje();
  for (const { token, operandos } of instrucciones) {
    const rango = OPERACIONES[token];
    if (!rango || !Array.isArray(operandos) || operandos.length < rango[0] || operandos.length > rango[1])
      throw new Error(`Instrucción incompatible: ${token}.`);
    const b = montaje.agregarBloque(token, operandos.length);
    operandos.forEach((texto, slot) => {
      const contenido = parametroDesdeTexto(texto);
      const trazos = TRAZOS[dibujos[texto]];
      if (trazos && contenido.tipo === 'etiqueta') contenido.trazos = structuredClone(trazos);
      const p = montaje.agregarParametro(contenido);
      montaje.acoplar(p.id, b.id, slot);
    });
  }
  ordenarMontaje(montaje);
  if (giros.length) {
    montaje.conexiones = [];
    for (let i = 1; i < montaje.bloques.length; i++) unirArticulado(montaje, montaje.bloques[i - 1], montaje.bloques[i], giros[i] * Math.PI / 180);
  }
  return montaje;
}

export function montajeEjemplo(ejemplo) {
  const instrucciones = ejemplo.codigo.split('\n').map(linea => {
    const [token, ...operandos] = linea.split(' ');
    return { token, operandos };
  });
  return montajeDesdeInstrucciones(instrucciones, ejemplo);
}
