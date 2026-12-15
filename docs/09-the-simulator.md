# The Simulator

Written by [Carla González Mina](https://github.com/Carlixgonzam).

Type three lines of SCuLPT and watch them turn into three blocks on a table. Drag them, snap their tiles, lift the whole sculpture and let it fall. Then run it one block at a time and watch the stacks grow. That's the 3D simulator: a digital twin of the physical set, running on the very same interpreter as the SCuLPTER IDE.

[Open the 3D simulator](https://darkoyd.github.io/SCuLPTER/simulador/)

![From text to blocks](/SCuLPTER/imgs/Simulator/simulator-build.webp)

It runs in your browser, nothing to install. Its interface is in Spanish, so keep this little dictionary at hand:

| In the simulator | Meaning |
| --- | --- |
| Mesa | Table, where you build |
| Ejecución | Execution, step by step |
| Ejemplos | Examples |
| Parámetro / Cuña | Parameter / Wedge |
| Construir bloques | Build blocks |
| Siguiente paso / Atrás | Step forward / Step back |
| Ver con gravedad | Turn gravity on |

## Building in 3D

### Real pieces, digital copies

Every piece on the table comes from the **STL models** of the real ones: the one and two parameter blocks, the connector, the nut and the wedge, measured in millimetres, just like on your printer.

The operation tiles are a fun one. They all live in a single STL sheet, and the simulator cuts each tile out of it by its position. Then it splits the tile in two: the body, and the top millimetre where the symbol is carved, which gets a darker colour so you can read it, exactly like a filament change. And Push? It doesn't even have its own model: it's the Pop tile turned around. Same arrow, opposite direction. (Keep that in mind, it comes back in the next chapter.)

Parameters are painted live. Stack labels are blue, numbers are sand and nil is grey, and if you draw a heart with **+ Parámetro**, your strokes become the texture of the tile. Drawings get a name too, and two tiles with the same name point to the same stack, just like on the whiteboard tiles.

### Snapping, millimetre by millimetre

At the bottom of the table you have the box of pieces: purple for the two parameter block, yellow for the one parameter block and pink for arithmetic. Drag a block to the table and its tiles snap into their holders, 20 mm apart, like the magnets on the real block.

![Snapping, with the real measurements](/SCuLPTER/imgs/Simulator/simulator-snapping.png)

Blocks join through connectors, and the measurements come straight from the printed pieces: a two parameter block is 50 mm long, a one parameter block 30 mm, and the connector adds 29.5 mm. Drop a block within 65 pixels of the free end of the last one and it snaps there, so the new block starts exactly where the connector ends.

A joint can also turn up to 60° either way, flat on the table. That's how the examples build arches, horseshoes and zigzags. The shape doesn't change the program: what counts is the chain of connections, read from the screw onwards.

Before every run the table checks each connection again: is the next block still within 1 mm and 1° of where its connector says it should be? If two blocks are not joined, it tells you: **Montaje incompleto**, and which blocks are missing their connector.

### Let it fall

Press **Ver con gravedad**, grab one end of the sculpture and lift it. It behaves like a chain: every connector is a joint, every block hangs from the one before, and gravity pulls them all down. Let go, and each block turns on its joint until it rests on the table again. **Repetir caída** lifts the whole sculpture 18 cm and drops it.

There is no physics library behind it, just a hundred lines of **Verlet integration**, the same trick many games use for ropes and cloth. Each joint is a point, and each block is a stick of fixed length between two points. Every frame does three things:

![Verlet integration, in three steps](/SCuLPTER/imgs/Simulator/simulator-chain.png)

1. **Move.** A point doesn't store its speed. It stores where it was one frame ago, and the difference is its speed. Multiplying it by 0.94 works as air friction, and it is capped at 35 mm per frame, so nothing flies away.
2. **Fall.** Gravity pulls every point down by 9,810 mm/s², times the frame time squared. The frame time is capped at 33 ms, so a slow frame can't launch the sculpture.
3. **Fix the lengths.** After falling, some blocks are longer or shorter than they really are. The engine walks the chain and moves the two ends of every block towards their real length, half each. The point under your mouse never moves, so the other end takes the whole correction. It repeats that 12 times per frame.

Two more rules keep it believable. Two blocks in a row can't fold onto each other: the points two joints apart must stay at least 65% of the two lengths apart. And the table pushes back: if a block goes below it, its points move up, and they lose 35% of their sideways speed, like friction.

## Inside the simulator

![How the simulator is built](/SCuLPTER/imgs/Simulator/simulator-architecture.png)

The simulator never decides on its own what a SCuLPT program means. SCuLPTER's Lexer, Parser and Interpreter, the ones from [Under the Hood](/SCuLPTER/documentation/under-the-hood), are compiled to JavaScript with Scala.js. A small bridge, `PuenteJS.scala`, exports two functions: one that only checks a program and one that runs it. A program is valid on the table exactly when it is valid in the IDE.

### The assembly

Everything on the table lives in one place, the **assembly**. It has three collections:

| Collection | Type | What it keeps |
| --- | --- | --- |
| Blocks | Array | Each block and its slots. The order of the array is the order of the program |
| Pieces | Map from id to piece | Operations and tiles, snapped or loose |
| Connections | Array of pairs | Which block is joined to which |

A block knows which piece sits in each of its slots, and each piece knows which block it belongs to:

```
block = { id: "piece_1", operacion: "piece_2", parametros: ["piece_3", "piece_4"] }
piece = { id: "piece_3", tipo: "parametro", union: { bloqueId: "piece_1", slot: 0 } }
```

With that two-way link, finding where a tile is takes one look in the map instead of a search block by block. Your mouse, the editor and the camera reader all write to this same assembly. The 3D table is just a drawing of it.

### One instruction, many shapes

Follow `PUSH a 3` from the table to the stacks. At each stop it takes the shape that the next stop needs:

| Stop | Shape |
| --- | --- |
| Assembly | a block with operation `piece_2` and parameters `piece_3`, `piece_4` |
| SCuLPT text | `PUSH a 3` |
| Tokens (Lexer) | `PUSH` · `STACK a` · `NUMBER 3` |
| Tree (Parser) | `BinaryStatement(PUSH, StackExpr(a), NumberExpr(3))` |
| Stacks (Interpreter) | `a: [3]` |

The stacks are a `Map[String, List[Option[Double]]]`: a name leads to a list whose first element is the top, so pushing and popping cost the same however tall the stack is. `None` is the empty value, drawn as `#`.

### Off the main thread

The interpreter runs in a **Web Worker**, a separate thread, so the 3D scene keeps moving while a long program runs. That brings a small race: you can move a tile while the Worker is still busy with the old table. So every request carries a **revision number**, the Worker answers with that same number, and an answer with an old number is thrown away. If the Worker doesn't answer in 10 seconds, the simulator stops it and says so.

## Step by step

![The Execution page, one step at a time](/SCuLPTER/imgs/Simulator/simulator-run.webp)

On the **Ejecución** page the next block is framed on the table, every stack is drawn as a tower, and the trace table fills up one row per step.

Here's the trick: Scala runs the whole program at once, and hands back the **trace**, an array with a copy of every stack after every instruction. For `PUSH a 3`, `PUSH a 2`, `ADD a`:

![The trace, and the index that walks it](/SCuLPTER/imgs/Simulator/simulator-trace.png)

**Siguiente paso** adds 1 to an index and **Atrás** subtracts 1. Going back doesn't undo anything: it just shows the previous cell, so it costs the same after one step or after a Jump. Each cell is a full copy of the stacks, turned into plain JavaScript arrays by the bridge. With small programs and a cap on the steps, that is cheap, and it makes every step one array lookup.

A loop that never ends would make the trace endless, so the bridge stops at 2,000 steps and says so. That's why **Fibonacci sin fin** can't hang your browser.

### Who catches each mistake

| What happened | Who notices | What you see |
| --- | --- | --- |
| A tile, an operation or a connector is missing | The assembly | **Montaje incompleto**, and the block that needs it |
| An instruction is malformed | Scala's parser | **Programa inválido** |
| It fails while running, like adding to an empty stack | Scala's interpreter | **Error de ejecución**, on the block that failed |
| More than 2,000 steps | The bridge | **Ejecución detenida por límite** |
| Scala doesn't answer in 10 seconds | The page | **No se pudo ejecutar** |
| Everything is fine | Scala | **Programa válido** |

The empty value is drawn as `#`. Dividing by zero produces it, arithmetic with it stops the program, and Question jumps when it finds it.

## Examples

![Examples page](/SCuLPTER/imgs/Simulator/simulator-examples.jpg)

The **Ejemplos** page has 25 programs, from adding two values to Factorial, Insertion Sort and an endless Fibonacci. Each one says what it should leave on the stacks, and some are built in shapes, so you can see that the shape never changes the result. The arch from the animations is one of them. Here it is, ready to open in the IDE:

```sculpt
PUSH suma 0
PUSH n 4
DUP n
MOV suma n
ADD suma
SUB n 1
DUP n
? n
JMP -6
```

It adds 4 + 3 + 2 + 1 + 0 and leaves 10 in `suma`, in 36 steps.

![Heapsort, the longest example](/SCuLPTER/imgs/Simulator/simulator-heapsort.jpg)

The final boss is **Heapsort**: 216 blocks and about 1,600 steps. It simulates an array with two stacks and uses Jump to come back from a subroutine. Good luck building that one with real pieces!

## Run it on your computer

Everything lives in the `simulador` folder of the repository:

```
npm install
npm run build:simulator
npm run test:simulador
```

`build:simulator` compiles SCuLPTER's interpreter with [Scala CLI](https://scala-cli.virtuslab.org/). Then serve the `simulador` folder with any static web server.

The simulator can also be fed by cameras that read a real sculpture from the table. That's the next chapter: [Reading Sculptures](/SCuLPTER/documentation/reading-sculptures).
