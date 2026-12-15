# Reading Sculptures

Written by [Carla González Mina](https://github.com/Carlixgonzam).

What if you could just build, and the computer read your sculpture on its own? That's what the **reader** does. One or more cameras look at the table while you sculpt, recognise every block, operation and parameter, and send the program to the [simulator](/SCuLPTER/documentation/the-simulator), ready to run step by step.

![From the table to the simulator](/SCuLPTER/imgs/Simulator/vision-overview.jpg)

On the left, the sculpture on the table. In the middle, what the cameras recognised. On the right, the program the simulator built from it. Nobody typed anything!

Why not just read the text on each piece? Because a face is 15 mm wide and the camera sees it at an angle, half covered by the next block or by a hand. So the reader is built on one idea: **vision proposes, the language decides**. The cameras never pick a single answer. They keep their doubts, a few candidates with a confidence each, and SCuLPTER's own interpreter picks the first combination that is a valid program.

## The pipeline

![The reader, from the camera to the simulator](/SCuLPTER/imgs/Simulator/reader-pipeline.png)

The reader is about 1,500 lines of Python in the `lector` folder, and every module is one step of the drawing:

| Step | File | What it does |
| --- | --- | --- |
| Cameras | `camaras.py` | One thread per camera, keeps the newest frame |
| Detector | `detector.py` | YOLO finds every piece, all cameras in one batch |
| Reading | `lectura.py` | Groups faces into blocks and blocks into a chain |
| Tiles | `fichas.py` | A small classifier names each parameter tile |
| Voting | `votacion.py` | Lines up the readings of the last 8 seconds and votes slot by slot |
| Stable | `grafo.py` | Only changes the program after 3 equal votes |
| Verdict | `lenguaje.py` | Asks Scala, through Node, whether it is a valid program |
| Sending | `servidor.py` | JSON over a WebSocket on port 8765, the page on port 8000 |

A reading takes about 40 ms with an iPhone at 1920 × 1080: 32 ms for the detector and 6 ms for the tiles.

## Always the newest frame

![Camera threads and the main loop](/SCuLPTER/imgs/Simulator/reader-capture.png)

Each camera has its own thread that reads without stopping and keeps only the last frame, with its time:

```
with self.candado:
    self.cuadro = cuadro
    self.hora = time.time()
```

The lock stops the main loop from taking a frame while the thread is halfway through writing it. Up to 5 times a second, the main loop takes the newest frame of every camera, reads them all and goes back to sleep. Old frames never pile up, so the reader is never behind the table. If a phone drops off the wifi, its thread reconnects on its own.

## Finding the pieces

![Everything together: PUSH, PUSH, MOV, DIV, NEG](/SCuLPTER/imgs/Simulator/vision-detections.jpg)

The frames of all the cameras go to **YOLO** in a single batch, on the Mac's GPU. It knows 17 classes: the block, the parameter, the 13 operations, the connector and the T connector. For every piece it returns a box: a class, four coordinates and a confidence.

```
@dataclass
class Caja:
    clase: str
    x1: float
    y1: float
    x2: float
    y2: float
    confianza: float
```

Boxes from 0.2 confidence up are kept. If two boxes of the same class overlap more than 45% (intersection over union), they are the same piece and only one stays. In the photo, purple boxes are blocks, orange boxes are operations and green boxes are parameter tiles.

![What the network sees, layer by layer](/SCuLPTER/imgs/Simulator/vision-layers.jpg)

These images show what happens inside the detector. Top row: the photo it receives, then one of its first layers, which only sees edges and the grain of the wood, then a deeper one, which already separates the sculpture from the table. Bottom row: where it looks for operations, for parameter tiles and for whole blocks. Nobody told it where to look, it learned it from the photos we labelled.

## From boxes to instructions

YOLO hands back loose boxes, with no relation between them. `lectura.py` turns them into lines of a program with four rules, all measured in pixels on the image. That's why the cameras don't need any calibration.

![Four rules turn boxes into a program](/SCuLPTER/imgs/Simulator/reader-rules.png)

1. **Group.** Every face goes to the block whose box contains it. If two blocks contain it, the one with the nearer centre wins.
2. **Order the tiles.** Inside a block, the tile nearest to the operation is the first parameter and the next one is the second.
3. **Chain.** Start at the block farthest from the middle of all of them, which has to be one of the two ends, and always jump to the nearest block not used yet. It's the nearest neighbour heuristic, and for a chain of blocks on a table it's enough.
4. **Pick the direction.** Inside every block you read from the operation towards its tiles. If, added up over the whole chain, that direction goes against the chain, the chain is turned around.

## Naming every tile

![Tiles as the reader sees them](/SCuLPTER/imgs/Simulator/vision-tokens.jpg)

YOLO knows where a tile is, but not what is drawn on it. `fichas.py` crops every tile and a small classifier gives back its three most likely names with their confidence. Parameter tiles are drawn by hand, so the tile reader learned from 2,787 crops of real tiles. Top row: a **b**, an **a** and a **3**, all read with full confidence. Bottom row: a **2**, also right; a **b** that it read as a 2, one of its few mistakes; and a heart, which it had never seen.

This is `PUSH a 3` as one camera reads it. Every line is a slot, and slot 0 is always the operation:

```
[
    [("PUSH", 0.90), ("POP", 0.45)],
    [("a", 0.95), ("b", 0.03), ("1", 0.01)],
    [("3", 0.88), ("2", 0.09), ("1", 0.02)],
]
```

POP shows up even though YOLO only saw a PUSH. They are the same arrow turned around, so the reader always adds the twin with half the confidence. All three names are kept, not just the best one, so the reader can change its mind when Scala rejects the first.

## Voting

A single reading fails often: it's enough for YOLO to miss one face. `votacion.py` gathers the readings of every camera from the last 8 seconds and makes one program out of them:

1. **Line up** every reading with the longest one, the way you compare two texts. If a camera missed a block, the others don't slide out of place.
2. **Drop** the blocks that show up in less than half of the readings.
3. **Add up** the confidence of every candidate in every slot.
4. **Leave a gap** in a slot where fewer than two readings agree on the first choice.
5. **Ask Scala** about the combinations, from the most likely down, and keep the first valid one.

### Lining up the readings

![Needleman–Wunsch, on two readings](/SCuLPTER/imgs/Simulator/reader-alignment.png)

Step 1 is a classic of **dynamic programming**: the Needleman–Wunsch algorithm, the one that aligns DNA sequences. The blocks of one reading are the rows and the blocks of the other one are the columns. Every cell holds the best score for lining up the blocks so far, taking the best of three moves: pair the two blocks, skip a row or skip a column. A pair scores 2 if the operation matches, minus 1 if it doesn't, and 1 more for every tile that matches. Skipping a block costs 1.

Then you walk back from the bottom-right corner, following the circled numbers: `ADD a` goes with `ADD a`, `PUSH a 2` stays without a partner and `PUSH a 3` goes with `PUSH a 3`. With n blocks the table has n² cells, and each one is computed only once.

### Counting the votes

![Votes for one slot, and Scala as the referee](/SCuLPTER/imgs/Simulator/reader-votes.png)

Every slot has two counters, Python's `Counter`, a dictionary that adds. The **score** adds up the confidence of every name and decides the order. The **support** counts how many readings put that name first, and decides whether there is an answer at all: if the winner doesn't have at least two readings on its side, the slot is left as a gap (`_`) and travels to the simulator as `<sin leer>`.

A gap is never filled with `nil`. `nil` is a real value of the language: the program would run, and it would be wrong.

### The language corrects the vision

With up to three names per slot, the reader builds every combination and sorts them by their summed score. Then it asks Scala's parser about them, best first, and keeps the first one it accepts. If the vote says Pop with two tiles, `POP a 3` is rejected, because Pop takes a single tile, and `PUSH a 3` is accepted.

Here Scala checks the shape of each instruction: how many tiles it takes and of what kind. An empty stack doesn't show yet: that shows up when the program runs. Asking Scala costs a trip to another process, and the same texts come back every round, so a dictionary keeps every answer and each instruction is asked only once.

Python never re-implements the rules of SCuLPT. It runs `interprete.js`, the same file the simulator uses, in Node. If SCuLPTER changes, the reader follows without touching a line.

### Eight seconds of memory

![How long a change takes to show up](/SCuLPTER/imgs/Simulator/reader-memory.png)

The memory is a dictionary whose key is the camera and the time, and whose value is the reading. Every round the new readings go in and the old ones are deleted, so it never grows without limit.

Those 8 seconds have a cost. Swap a tile and the screen changes after about 4 seconds, when the new readings become the majority. With `--memoria 2` it takes 1.4 seconds, but then a hand covering a piece for 2 seconds is enough to change the program.

## Stable, and only when it changes

![The dependency graph](/SCuLPTER/imgs/Simulator/reader-graph.png)

`grafo.py` connects the steps like a spreadsheet: when a reading comes in, only what depends on it is recalculated. The chain is cameras, voting, stable program and verdict.

- **Once per round.** Every step is computed after all the cameras of the round are in, so new and old data never mix.
- **Only if it changes.** If a result comes out the same, the next step never hears of it. The browser gets a message only when the program changes, with its version number.
- **Stable before fast.** The program on screen only changes when the vote gives the same program 3 times in a row, so it doesn't flicker while you move your hands.

The message the simulator receives looks like this:

```
{
  "tipo": "programa",
  "version": 4,
  "instrucciones": [
    {"token": "PUSH", "operandos": ["a", "3"]},
    {"token": "PUSH", "operandos": ["a", "2"]},
    {"token": "ADD", "operandos": ["a"]}
  ]
}
```

The camera views travel through the same WebSocket as JPEG images, and their first byte says which camera they come from.

## Why these data structures

| Structure | Where | Why | Cost |
| --- | --- | --- | --- |
| List of boxes | Detection | It is walked through whole every frame, nothing to search | n |
| Nested lists | Reading | The position already says which block and which slot | n |
| Dictionary | Memory and Scala cache | Finds or deletes by key | 1 |
| Table | Alignment | Compares every pair once, without repeating work | n² |
| Counter | Voting | Adds votes by name | 1 per vote |
| Graph in a list | Updates | One pass recalculates only what changed | 1 per node |

None of this is what limits the speed: of the 40 ms of a reading, 32 belong to the detector.

## How it learned

![A photo labelled by hand](/SCuLPTER/imgs/Simulator/vision-labeling.jpg)

The detector is trained with photos of the pieces on the table, in rounds:

![Training rounds](/SCuLPTER/imgs/Simulator/reader-training.png)

1. **Photograph.** `capturar` saves a photo per camera every 1.5 seconds while you move the pieces.
2. **Label by hand** the first 50 photos in CVAT, drawing the boxes.
3. **Train.** `entrenar` starts from YOLO26n, with 1280 pixel images, because most boxes take less than 10% of the photo. 80 epochs by default; the last round used 150.
4. **Fix instead of draw.** `prellenar` uses that model to label the new photos, and in CVAT you only fix its mistakes.
5. **Repeat** with more photos.

The tile classifier is separate, a YOLO26n-cls trained on 112 pixel crops for 20 epochs. Its labels come for free: we knew which program was on the table, so every crop already had its answer.

Every version of the detector was graded on the same 112 table photos:

| Detector | mAP50 | Pieces found (recall) |
| --- | --- | --- |
| v1 | 0.40 | 24% |
| v2 | 0.38 | 38% |
| v3 | 0.57 | 51% |
| v4 | 0.64 | 61% |
| v5, the one in use | 0.70 | 55% |

It finds blocks (0.90) and parameter tiles (0.87) very well, and doubts more when saying which operation it is: Neg scores 0.22 and the T connector 0.25. Its mistakes aren't random. It confuses drawings that look alike: it reads 21% of the Pops as Push, and it often misses an Add or takes it for a Neg. That's why the reader joins several readings and lets Scala have the last word.

## How well it reads

The detector grade scores loose photos. What matters is the whole program, so `capturar --programa` records bursts of known programs and `medir` counts in how many instants the reading matches exactly what was on the table.

With an iPhone, the reader gets the whole program right in **75%** of the measured instants: 242 of 323. Most of those programs were in the training photos, so the honest number for a new program is the one from the two it had never seen: **69%**, 35 of 51. The tile classifier gets 98% of the tiles right in programs it had never seen.

## What we learned

![PUSH and POP](/SCuLPTER/imgs/Simulator/vision-mirror.jpg)

| We chose | Instead of | Because |
| --- | --- | --- |
| Reading the pieces as they are | Sticking markers on them | The pieces were already printed |
| Training a detector | Comparing with templates | The hand drawn symbols didn't look like the reference renders |
| Voting the text of every camera | Rebuilding the table in 3D | No calibration, and a camera can join while it reads |
| Writing the reader again | Keeping the first prototype | In two months it hadn't read a single real program |
| YOLO telling which operation it is | Finding the face and comparing it later | One pass per frame solves all 13 operations |
| Leaving a gap | Filling it with `nil` | `nil` is a value: the program would run, and be wrong |
| Voting 8 seconds of readings | Voting only the last instant | A face YOLO misses in one frame doesn't break the program |

Rewriting the reader took the vision code from about 11,600 lines of Python to under 1,500. And don't flip the training photos to have more of them: a mirrored Push is a Pop.

The reader reads chains of blocks, jumps included. T connectors and physical loops are out of reach for now, and when both readings are valid the language can't tell Move from Push, or Subtract from Divide: there, only the detector's confidence decides. Next steps: reading full 3D sculptures with T connectors, calibrating the cameras without markers to merge them all on the plane of the table, and recognising new tiles without training again.

## Try it yourself

The reader is written in Python and lives in the `lector` folder of the repository. You need Python 3, a camera and the trained models:

```
python3 -m pip install -r lector/requirements.txt
npm install
npm run build:simulator
mkdir -p lector/modelos
curl -L -o lector/modelos/detector.pt https://github.com/FLAGlab/SCuLPTER/releases/download/modelos-v1/detector.pt
curl -L -o lector/modelos/fichas.pt https://github.com/FLAGlab/SCuLPTER/releases/download/modelos-v1/fichas.pt
python3 -m lector --camaras 0
```

The numbers after `--camaras` are the cameras of your computer, and you can give several. To use a phone, install an app that streams its camera over wifi, like IP Webcam on Android, and write its IP address instead, for example `192.168.1.20`. An iPhone next to a Mac works as a regular camera.

Then open http://localhost:8000, and on the table turn on **Leer desde las cámaras**. The camera views show up next to the program, with a box and a number for every block in reading order. You can also add a phone from there, while it reads. Build slowly, take your hands away, and the program shows up about 4 seconds later.

![Three cameras and the program they read, at the same time](/SCuLPTER/imgs/Simulator/simulator-cameras.jpg)

The reader has 37 tests that run without a camera: `python3 -m pytest lector/tests`. The full guide, with how to take photos, label them, train both networks and measure the reader, is in the [reader's README](https://github.com/FLAGlab/SCuLPTER/blob/main/lector/README.md) (in Spanish).
