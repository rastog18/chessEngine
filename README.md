# Chess Engine

A two-player chess game in Python and pygame. This README explains **how the logic works**: how the board is stored, how legal moves are found, and how the special rules (pins, checks, promotion, en passant) are handled.

---

## Contents

1. [Running the game](#1-running-the-game)
2. [The three files](#2-the-three-files)
3. [How the board is stored](#3-how-the-board-is-stored)
4. [The `Move` object](#4-the-move-object)
5. [Playing a move from two clicks](#5-playing-a-move-from-two-clicks)
6. [Finding legal moves: pins and checks](#6-finding-legal-moves-pins-and-checks)
7. [Getting out of check](#7-getting-out-of-check)
8. [King moves](#8-king-moves)
9. [Checkmate and stalemate](#9-checkmate-and-stalemate)
10. [Pawn promotion](#10-pawn-promotion)
11. [En passant](#11-en-passant)
12. [Undo](#12-undo)
13. [Castling](#13-castling)
14. [What's done and what isn't](#14-whats-done-and-what-isnt)

---

## 1. Running the game

Run it from the project folder (the one that contains `Chess/`):

```bash
python -m Chess.chessMain
```

It has to be run from there because the imports are `from Chess import ...` and the sound paths start with `Chess/sounds/`.

**Controls**
- Click a piece, then click the square to move it to.
- Click the same piece again to deselect it.
- Press **Z** or click **Undo move** to take back a move.
- Use the side panel to pick a board and a piece set.

---

## 2. The three files

| File | What it does |
|---|---|
| `chessEngine.py` | The rules. It holds the board, finds legal moves, and plays and undoes moves. It knows nothing about the screen. |
| `chessMain.py` | The game loop. It reads clicks and keys, asks the engine for legal moves, plays them, and plays the sounds. |
| `chessUI.py` | The drawing. It draws the board, pieces, highlights, side panel and promotion picker, and it **never changes the game**. The Undo button just sends a fake **Z** key press. |

---

## 3. How the board is stored

The board is an 8×8 list of strings. Each square holds two letters: **colour** + **piece**.

```
"wK" = white king   "bp" = black pawn   "--" = empty square
 p = pawn   N = knight   B = bishop   R = rook   Q = queen   K = king
```

Squares are `(row, col)` pairs. **Row 0 is the top of the board (Black's side)**:

```
        col: 0  1  2  3  4  5  6  7
             a  b  c  d  e  f  g  h
row 0  (8)   bR bN bB bQ bK bB bN bR
row 1  (7)   bp bp bp bp bp bp bp bp
  ...
row 6  (2)   wp wp wp wp wp wp wp wp
row 7  (1)   wR wN wB wQ wK wB wN wR
```

So **white pawns move up (row − 1)** and **black pawns move down (row + 1)**. The code uses `d = -1` for white and `d = 1` for black everywhere.

Directions are `(dr, dc)` steps, for example `(0, 1)` = right and `(-1, -1)` = up-left. They're defined once at the top of `GameState`:

```python
ROOK_DIRECTIONS   = up, down, left, right
BISHOP_DIRECTIONS = the 4 diagonals
KNIGHT_DIRECTIONS = the 8 L-shaped jumps
KING_DIRECTIONS   = all 8 neighbours
```

The queen uses rook directions + bishop directions.

---

## 4. The `Move` object

A `Move` records everything needed to **play it and undo it**:

| Field | Meaning |
|---|---|
| `startRow, startCol` | Where the piece starts |
| `endRow, endCol` | Where the piece lands |
| `pieceMoved` | The piece that moves, e.g. `"wp"` |
| `pieceCaptured` | The piece that gets taken (`"--"` if none) |
| `enPassRow, enPassCol` | For en passant only: the square of the pawn being taken. `-1` for every other move. |
| `moveID` | A number made from the 4 coordinates, e.g. e2→e4 = `6444` |

Two moves are **equal if their `moveID`s match** (`__eq__`). That's how a move built from two clicks can be matched against the list of legal moves.

---

## 5. Playing a move from two clicks

In `chessMain.py`:

1. The first click selects a square, and the second click picks where to go.
2. A `Move` is built from the two squares.
3. The loop looks for an **equal** move in `validMoves`, the list of legal moves.
4. If it finds one, it plays **the move from `validMoves`, not the one built from the clicks**.

**Why step 4 matters:** a move built from clicks only knows its start and end squares. The move from `validMoves` was made by the engine, so it also carries extra information, such as which pawn an en passant capture takes. Playing the click-built move would lose that.

5. If no match is found, the illegal-move sound plays.
6. After any move or undo, the legal moves are worked out again for the new position.

---

## 6. Finding legal moves: pins and checks

Move generation is done by **`advancedGetValidMoves`**.

### The idea

A simple engine would try every move, see whether the king ends up in check, and undo it. That's slow. This engine instead **looks outward from its own king once**, before generating any moves, and finds:

- **checks**: enemy pieces attacking the king right now
- **pins**: your own pieces that can't move freely, because moving them would expose the king

Once the engine knows those, each piece can generate its moves while simply respecting the pins and checks.

### How the scan works (`helpFindRBQChecks`)

From the king, walk outward in each direction, one square at a time:

```
King → . → . → [own piece] → . → [enemy rook]     = PIN   (own piece is pinned)
King → . → . → [enemy rook]                       = CHECK
King → . → [own piece] → [own piece] → ...        = nothing (two own pieces block each other)
King → . → [enemy knight] → ...                   = nothing (that piece can't attack along this line)
```

In short:
1. If you hit an **enemy piece that attacks along this line** and nothing was in between, that's a **check**.
2. If you hit **one own piece** first and then such an enemy piece, the own piece is **pinned**.
3. If you hit a second own piece, or an enemy piece that can't attack along this line, stop. This direction is safe.

`checkForPinsAndChecks` runs the scan for every kind of attacker:

| Attacker | Directions | How far |
|---|---|---|
| Knight | 8 jumps | 1 jump |
| Rook or queen | straight lines | up to 7 squares |
| Bishop or queen | diagonals | up to 7 squares |
| Pawn | the 2 forward diagonals | 1 square |
| Enemy king | all 8 neighbours | 1 square |

### What gets stored

- **`self.checks`**: a list of `(row, col, dr, dc)`. That's the checker's square, plus the **direction from the king toward it**.
- **`self.pins`**: a dict of `{(row, col) of pinned piece: (dr, dc) direction of the pin}`.

### How pinned pieces move

A pinned piece may still move, **but only along the pin line**, toward the attacker or back toward the king:

- **Rook, bishop, queen:** a move in direction `(dr, dc)` is allowed if it equals the pin direction or its opposite.
- **Pawn:** it can push forward if the pin is vertical. It can capture diagonally only if the pin runs along that same diagonal.
- **Knight:** a knight can never stay on a line, so **a pinned knight has no moves**.

---

## 7. Getting out of check

If there's **no check**, every generated move is legal.

If there's **one check**, there are three ways out:
1. **Move the king**
2. **Capture** the checking piece
3. **Block**: put a piece between the checker and the king

For options 2 and 3, the engine builds `validSquares`, the squares a non-king piece can move to:

```python
for i in range(1, 8):
    validSquare = (kingRow + i*dr, kingCol + i*dc)   # walk from the king toward the checker
    validSquares.add(validSquare)
    if validSquare == (checkRow, checkCol):          # reached the checker: stop
        break
```

**Example:**
```
  rank 1   . . . . K . . r      king e1, rook h1, direction (0, 1)
           a b c d e f g h
```
`validSquares = {f1, g1, h1}`. Moving to f1 or g1 blocks the check, and moving to h1 captures the rook.

Every non-king move that doesn't land on one of these squares is removed.

- **Knight check:** a knight jumps, so it can't be blocked. `validSquares` is just the knight's square.
- **Pawn check, or any checker right next to the king:** the loop runs once, so the only option is capturing it.
- **Double check:** two pieces give check at once. No single move can block or capture both, so **only king moves are allowed**.

---

## 8. King moves

The king is the one piece handled by **trying each move** (`getKingMoves`):

1. List the up to 8 neighbouring squares that aren't occupied by your own pieces.
2. For each one: play it, run `checkForPinsAndChecks` from the king's new square, then undo it.
3. Keep the move only if the king isn't in check there.

The try-and-undo approach is used because pins and checks are measured from the king's **current** square, and the king is the piece that's moving away from it.

---

## 9. Checkmate and stalemate

At the end of `advancedGetValidMoves`, if there are **no legal moves**:
- **in check**: **checkmate** (the side to move loses)
- **not in check**: **stalemate** (a draw)

`chessUI.drawEndGameText` then shows the banner.

---

## 10. Pawn promotion

A pawn reaching the last row **has to** become a queen, rook, bishop or knight.

**In the engine:**
1. `makeMove` sees a pawn land on row 0 or row 7 and sets `pawnPromotion = True`.
2. The board still shows a **pawn** on that square until a piece is chosen.
3. `promotePawn(r, c, piece)` puts the chosen piece there and clears the flag.

**In the game loop:**
1. While `pawnPromotion` is `True`, the picker (queen, knight, rook, bishop) is drawn **every frame, after** the board.
   - It has to be every frame because `drawGameState` repaints the whole screen every frame. Anything drawn only once would be covered on the next frame.
2. The next click goes to `getPromotionChoice`:
   - If it hits a piece, `promotePawn` runs and the legal moves are recalculated, since the new piece might give check.
   - Either way the click is **consumed** (`continue`), so it isn't also treated as a board click.

**Undo:** undoing the promoting move puts the **pawn** back, because `pieceMoved` is still `"wp"`, and clears `pawnPromotion`.

- It only clears the flag when the move being undone is a pawn reaching the last row.
- That limit is needed because `getKingMoves` also calls `undoMove` while it tries king moves. Clearing the flag on every undo would close the picker during move generation.

---

## 11. En passant

### The rule

When a pawn moves **two squares** and lands **right beside** an enemy pawn, the enemy pawn may capture it **as if it had only moved one square**. This is allowed **on the very next move only**.

```
Before:                          After e5 takes d6 en passant:
  rank 6   . . . . .               rank 6   . . . P .     ← white pawn lands on d6 (it was empty)
  rank 5   . . . p P               rank 5   . . . . .     ← black pawn on d5 is removed
           a b c d e                        a b c d e
  (Black just played d7-d5)
```

What makes en passant different from every other capture: **the captured pawn is not on the square the capturing pawn lands on.**

### Step 1: remember which pawn can be taken

Two fields in `GameState`:
- `canDoEnPassant`: `True` right after a pawn moves two squares
- `pawnForEnPassant`: the `(row, col)` of that pawn

At the start of every `makeMove`, both are reset. If the move is a pawn moving two squares, they're set to that pawn. This is what makes the capture last **one move only**.

### Step 2: generate the capture (`getPawnMoves`)

The capture is added only if **all** of these are true:
- `canDoEnPassant` is `True`
- your pawn is **not pinned**
- your pawn is on the **same row** as `pawnForEnPassant`
- your pawn is in the **next column over** (`abs(ec - c) == 1`)
- the capture **doesn't expose your king along the row** (see rare case 2 below)

The move goes **diagonally forward, behind the enemy pawn**: `(r + d, ec)`. The enemy pawn's square is saved in the move as `enPassRow, enPassCol`.

### Step 3: play it (`makeMove`)

The pawn moves as usual onto the empty square. Then, because `enPassRow != -1`, the square `(enPassRow, enPassCol)` is emptied. That removes the enemy pawn.

### Step 4: undo it (`undoMove`)

- The captured pawn is put back on `(enPassRow, enPassCol)`.
- `canDoEnPassant` and `pawnForEnPassant` are **rebuilt from the previous move** in `moveLog`. If that move was a pawn moving two squares, en passant is available again.

Rebuilding the state matters for two reasons:
- **After a real undo**, the en passant chance from the move before has to come back.
- **During move generation**, `getKingMoves` tries each king move and undoes it. Without the rebuild, that would wipe the en passant state before the pawns' moves are generated.

### Rare case 1: capturing a pawn that gives check

```
  rank 5   . . . p P . . .     ← Black just played d7-d5. The d5 pawn attacks e4: CHECK
  rank 4   . . . . K . . .
           a b c d e f g h
```
e5 takes d6 en passant removes the checking pawn, so it's legal.

But the check filter from [section 7](#7-getting-out-of-check) gives `validSquares = {d5}`, and this move lands on **d6**, so it would be thrown away.

**Fix:** the filter also keeps a move if the pawn it takes en passant (`enPassRow, enPassCol`) **is** the checking piece.

### Rare case 2: a capture that exposes your own king

```
  rank 5   K P p . . . . r     ← Black just played c7-c5
           a b c d e f g h
```
b5 takes c6 en passant would remove **both** b5 and c5 from rank 5 at once. The rook on h5 would then attack the king on a5, so the move is **illegal**.

Normal pin detection can't see this. Walking from the king, it finds **two** pawns in between, and usually two pieces in between means neither is pinned.

**Fix: `checkEnPassantPin`.** This only happens when the king is on the pawns' row:
1. If the king isn't on that row, the move is safe.
2. Otherwise, walk from the king toward the pawns, **skipping both pawns** as if they were already gone.
3. If the first piece reached is an **enemy rook or queen**, the capture is illegal, so it's not added.

Column and diagonal pins don't need this check, because `self.pins` already catches them.

---

## 12. Undo

Every played move is pushed onto `moveLog`. `undoMove` pops the last one and reverses it:

1. It puts `pieceMoved` back on the start square and `pieceCaptured` back on the end square.
2. For en passant, it puts the captured pawn back on its own square.
3. It switches the turn back.
4. It moves the king location back if a king moved.
5. It rebuilds the en passant state from the new last move.
6. It clears `pawnPromotion` if a promotion was undone.

The king locations (`whiteKingLocation`, `blackKingLocation`) are stored separately so the pin and check scan can start from the king without searching the board. They're found on the board when the game starts, so test positions work without editing them by hand.

---

## 13. Castling

**Not implemented yet.** The king only moves one square.

---

## 14. What's done and what isn't

| Feature | Status |
|---|---|
| All normal piece moves | ✅ |
| Pins and checks | ✅ |
| Block or capture out of check, double check | ✅ |
| Checkmate and stalemate | ✅ |
| Pawn promotion (with a picker) | ✅ |
| En passant, including both rare cases | ✅ |
| Undo | ✅ |
| Castling | ❌ not yet |
| Draws by repetition, 50-move rule, not enough material | ❌ not yet |

### Leftover code

- `getValidMoves`, `inCheck` and `squareUnderAttack` are the older, slower way of finding legal moves (try every move, then check). The game uses `advancedGetValidMoves` instead.
- One rare en passant case isn't handled yet: a pawn pinned **diagonally** can't capture en passant, even along the pin line, which would be legal.
