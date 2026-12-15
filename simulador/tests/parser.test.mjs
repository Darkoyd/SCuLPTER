import test from 'node:test';
import assert from 'node:assert/strict';
import { sculptAnalizar } from '../generado/interprete.js';

test('una operación de un parámetro en la última línea es válida sin salto de línea final', () => {
  for (const codigo of ['PUSH a 1\nADD a', 'PUSH a 1\nADD a\n', 'SUB a', 'CMP a']) {
    const r = sculptAnalizar(codigo);
    assert.equal(r.valido, true, `${JSON.stringify(codigo)}: ${r.mensaje}`);
  }
});

test('una operación binaria en la última línea sigue siendo válida', () => {
  const r = sculptAnalizar('PUSH a 1\nADD a 2');
  assert.equal(r.valido, true);
  assert.deepEqual(r.instrucciones.at(-1).operandos, ['a', '2']);
});
