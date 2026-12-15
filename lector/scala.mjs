import { createInterface } from "node:readline";
import { sculptAnalizar } from "../simulador/generado/interprete.js";

console.log = (...partes) => console.error(...partes);

const lineas = createInterface({ input: process.stdin });
for await (const linea of lineas) {
  let respuesta;
  try {
    const { codigo } = JSON.parse(linea);
    const resultado = sculptAnalizar(codigo);
    respuesta = { valido: resultado.valido, etapa: resultado.etapa, mensaje: resultado.mensaje ?? "" };
  } catch (error) {
    // One bad line must not stop the validator for the rest of the session.
    respuesta = { valido: false, etapa: "entrada", mensaje: error.message };
  }
  process.stdout.write(JSON.stringify(respuesta) + "\n");
}
