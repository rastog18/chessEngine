"""
All the drawing / visual code for the chess game lives here.
This file only READS the game state; it never changes it. The one thing it can trigger is the
"Undo" button, and that just posts a 'Z' key press so chessMain's own undo handler does the work.

Layout:
    +-------------------------------+  +-------------------+
    | [avatar] Black   captured     |  |  Game / status    |
    +-------------------------------+  |  Move list        |
    |                               |  |  [ Undo ]         |
    |            board              |  |  Board themes     |
    |                               |  |  Piece themes     |
    +-------------------------------+  |                   |
    | [avatar] White   captured     |  |                   |
    +-------------------------------+  +-------------------+
"""
import pygame as pg
from pathlib import Path

# ---------------------------------------------------------------- sizes / layout
DIMENSION = 8
CELL_SIZE = 80
BOARD_SIZE = CELL_SIZE * DIMENSION
WIDTH = HEIGHT = BOARD_SIZE            # size of the board itself

MARGIN = 24
BAR_H = 52                             # player bar above / below the board
BOARD_X = MARGIN
TOP_BAR_Y = 16
BOARD_Y = TOP_BAR_Y + BAR_H + 8
BOTTOM_BAR_Y = BOARD_Y + BOARD_SIZE + 8
PANEL_X = BOARD_X + BOARD_SIZE + MARGIN
PANEL_W = 368
PANEL_Y = TOP_BAR_Y
WINDOW_WIDTH = PANEL_X + PANEL_W + MARGIN
WINDOW_HEIGHT = BOTTOM_BAR_Y + BAR_H + 16
PANEL_H = WINDOW_HEIGHT - PANEL_Y - 16
BOARD_RECT = pg.Rect(BOARD_X, BOARD_Y, BOARD_SIZE, BOARD_SIZE)

# ---------------------------------------------------------------- colours
BG = (48, 46, 43)
PANEL_BG = (38, 36, 33)
PANEL_ROW_ALT = (43, 41, 38)
BUTTON = (58, 55, 51)
BUTTON_HOVER = (72, 69, 64)
TEXT = (235, 235, 235)
TEXT_DIM = (160, 158, 154)
ACCENT = (129, 182, 76)                 # green: selected theme outline etc.
LAST_MOVE_COLOR = (255, 255, 50, 105)
SELECTED_COLOR = (255, 255, 50, 140)
HOVER_BORDER = (255, 255, 255, 150)
MOVE_HINT_COLOR = (0, 0, 0, 40)
CHECK_COLOR = (235, 50, 50, 170)         # red: king in check

# ---------------------------------------------------------------- assets / themes
ASSET_DIR = Path(__file__).parent
BOARD_DIR = ASSET_DIR / "boards"
PIECE_DIR = ASSET_DIR / "pieces"
PIECES = ["wp", "wR", "wN", "wB", "wQ", "wK", "bp", "bR", "bN", "bB", "bQ", "bK"]
PIECE_VALUE = {"p": 1, "N": 3, "B": 3, "R": 5, "Q": 9}
START_COUNT = {"p": 8, "N": 2, "B": 2, "R": 2, "Q": 1}
FRIENDLY_NAMES = {"9rdwe": "Green", "icy_sea": "Icy Sea"}   # nicer labels for file names

IMAGES = {}            # current piece set, scaled to CELL_SIZE (same name as before)
_pieceSets = {}        # set name -> {piece: full-size surface}
_boardImages = {}      # board name -> full-size surface
_boardNames = []
_pieceSetNames = []
_state = {"board": None, "pieces": None}
_cache = {}            # scaled surfaces, rebuilt when the theme changes
_fonts = {}
_rects = {}            # clickable areas in the side panel
_cursor = [None]


def _prettyName(stem):
    return FRIENDLY_NAMES.get(stem, stem.replace("_", " ").title())


def _font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = pg.font.SysFont("helveticaneue,segoeui,arial", size, bold=bold)
    return _fonts[key]


def loadImages():
    """Load every board image and every piece set. Must be called after pg.display.set_mode()."""
    pg.font.init()
    for path in sorted(BOARD_DIR.glob("*.png")):
        _boardImages[path.stem] = pg.image.load(str(path)).convert()
        _boardNames.append(path.stem)

    for folder in sorted(p for p in PIECE_DIR.iterdir() if p.is_dir()):
        files = {f.stem.lower(): f for f in folder.glob("*.png")}   # some sets use 'wk', others 'wK'
        if all(piece.lower() in files for piece in PIECES):
            _pieceSets[folder.name] = {
                piece: pg.image.load(str(files[piece.lower()])).convert_alpha() for piece in PIECES}
            _pieceSetNames.append(folder.name)

    if not _boardNames or not _pieceSetNames:
        raise FileNotFoundError("Need at least one image in Chess/boards and one full set in Chess/pieces")
    _state["board"] = "9rdwe" if "9rdwe" in _boardNames else _boardNames[0]
    _state["pieces"] = "classic" if "classic" in _pieceSetNames else _pieceSetNames[0]
    _layoutPanel()
    _rebuildCache()


def _scaled(surface, size):
    return pg.transform.smoothscale(surface, (size, size))


def _rebuildCache():
    """Scale the chosen board/pieces once, so each frame is just blits."""
    pieceSet = _pieceSets[_state["pieces"]]
    IMAGES.clear()
    IMAGES.update({p: _scaled(img, CELL_SIZE) for p, img in pieceSet.items()})
    _cache["small"] = {p: _scaled(img, 22) for p, img in pieceSet.items()}
    _cache["avatar"] = {p: _scaled(img, 36) for p, img in pieceSet.items()}

    board = _scaled(_boardImages[_state["board"]], BOARD_SIZE)
    lightColor = pg.transform.average_color(board, pg.Rect(0, 0, CELL_SIZE, CELL_SIZE))[:3]
    darkColor = pg.transform.average_color(board, pg.Rect(CELL_SIZE, 0, CELL_SIZE, CELL_SIZE))[:3]
    def lum(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    def labelOn(square):
        """Use the other square's colour for labels (like real boards), unless that's too faint."""
        other = darkColor if square == lightColor else lightColor
        if abs(lum(lightColor) - lum(darkColor)) >= 70:
            return other
        return (60, 60, 60) if lum(square) > 128 else (235, 235, 235)

    font = _font(15, bold=True)
    lowContrast = abs(lum(lightColor) - lum(darkColor)) < 70

    def drawLabel(text, color, pos):
        """Blit a label; on low-contrast / textured boards give it a thin halo so it stays readable."""
        surf = font.render(text, True, color)
        if lowContrast:
            halo = font.render(text, True, (245, 245, 245) if lum(color) < 128 else (30, 30, 30))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                board.blit(halo, (pos[0] + dx, pos[1] + dy))
        board.blit(surf, pos)
        return surf

    for i in range(DIMENSION):
        # rank numbers down the left edge, file letters along the bottom edge
        drawLabel(str(DIMENSION - i), labelOn(lightColor if i % 2 == 0 else darkColor), (4, i * CELL_SIZE + 3))
        letter = "abcdefgh"[i]
        w, h = font.size(letter)
        drawLabel(letter, labelOn(darkColor if i % 2 == 0 else lightColor),
                  ((i + 1) * CELL_SIZE - w - 4, BOARD_SIZE - h - 2))
    _cache["board"] = board
    _cache["lightColor"] = lightColor
    _cache["darkColor"] = darkColor


# ---------------------------------------------------------------- input helpers
def getSquareUnderMouse(pos):
    """Convert a window (x, y) into a board (row, col)."""
    col = (pos[0] - BOARD_X) // CELL_SIZE
    row = (pos[1] - BOARD_Y) // CELL_SIZE
    return min(max(row, 0), DIMENSION - 1), min(max(col, 0), DIMENSION - 1)


def handleEvent(e):
    """
    Handles clicks that belong to the UI (theme pickers, undo button, empty space).
    Returns True if the event was used here, so chessMain should ignore it.
    Returns False for clicks on the board, which chessMain handles as before.
    """
    if e.type != pg.MOUSEBUTTONDOWN:
        return False
    if e.button in (4, 5):          # scroll wheel / trackpad scroll: never treat as a click
        return True
    if BOARD_RECT.collidepoint(e.pos):
        return False
    if e.button == 1:
        for name, rect in _rects["boards"]:
            if rect.collidepoint(e.pos):
                _state["board"] = name
                _rebuildCache()
        for name, rect in _rects["pieces"]:
            if rect.collidepoint(e.pos):
                _state["pieces"] = name
                _rebuildCache()
        if _rects["undo"].collidepoint(e.pos):
            pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_z, mod=0, unicode="z", scancode=0))
    return True


def _updateCursor(mousePos):
    clickable = BOARD_RECT.collidepoint(mousePos) or _rects["undo"].collidepoint(mousePos) or any(
        r.collidepoint(mousePos) for _, r in _rects["boards"] + _rects["pieces"])
    want = pg.SYSTEM_CURSOR_HAND if clickable else pg.SYSTEM_CURSOR_ARROW
    if _cursor[0] != want:
        try:
            pg.mouse.set_system_cursor(want)
        except pg.error:
            pass
        _cursor[0] = want


# ---------------------------------------------------------------- board drawing
def _squareRect(r, c):
    return pg.Rect(BOARD_X + c * CELL_SIZE, BOARD_Y + r * CELL_SIZE, CELL_SIZE, CELL_SIZE)


def _fillSquare(overlay, r, c, rgba):
    pg.draw.rect(overlay, rgba, pg.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE))


def drawBoard(screen):
    screen.blit(_cache["board"], (BOARD_X, BOARD_Y))


def drawHighlights(screen, gs, sqSelected, mousePos):
    overlay = pg.Surface((BOARD_SIZE, BOARD_SIZE), pg.SRCALPHA)
    if gs.moveLog:
        last = gs.moveLog[-1]
        _fillSquare(overlay, last.startRow, last.startCol, LAST_MOVE_COLOR)
        _fillSquare(overlay, last.endRow, last.endCol, LAST_MOVE_COLOR)
    if gs.isInCheck:  # set by gs.advancedGetValidMoves() for the side to move
        kr, kc = gs.whiteKingLocation if gs.whiteToMove else gs.blackKingLocation
        _fillSquare(overlay, kr, kc, CHECK_COLOR)
    if sqSelected:
        r, c = sqSelected
        if 0 <= r < DIMENSION and 0 <= c < DIMENSION:
            _fillSquare(overlay, r, c, SELECTED_COLOR)
    if BOARD_RECT.collidepoint(mousePos):
        r, c = getSquareUnderMouse(mousePos)
        pg.draw.rect(overlay, HOVER_BORDER, pg.Rect(c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE), 3)
    screen.blit(overlay, (BOARD_X, BOARD_Y))


def drawPieces(screen, board):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = board[r][c]
            if piece != "--":
                screen.blit(IMAGES[piece], _squareRect(r, c))


def drawMoveHints(screen, gs, validMoves, sqSelected):
    """Dot on empty target squares, ring on squares where a capture is possible."""
    if not sqSelected:
        return
    r, c = sqSelected
    overlay = pg.Surface((BOARD_SIZE, BOARD_SIZE), pg.SRCALPHA)
    for move in validMoves:
        if move.startRow == r and move.startCol == c:
            center = (move.endCol * CELL_SIZE + CELL_SIZE // 2, move.endRow * CELL_SIZE + CELL_SIZE // 2)
            if gs.board[move.endRow][move.endCol] == "--":
                pg.draw.circle(overlay, MOVE_HINT_COLOR, center, int(CELL_SIZE * 0.16))
            else:
                pg.draw.circle(overlay, MOVE_HINT_COLOR, center, CELL_SIZE // 2 - 2, int(CELL_SIZE * 0.09))
    screen.blit(overlay, (BOARD_X, BOARD_Y))


# ---------------------------------------------------------------- player bars
def _capturedBy(board, color):
    """Pieces of the opponent that `color` has taken (worked out by comparing with the start position)."""
    enemy = "b" if color == "w" else "w"
    onBoard = {k: 0 for k in START_COUNT}
    for row in board:
        for piece in row:
            if piece[0] == enemy and piece[1] in onBoard:
                onBoard[piece[1]] += 1
    taken = []
    for kind in ["p", "N", "B", "R", "Q"]:
        taken += [enemy + kind] * max(START_COUNT[kind] - onBoard[kind], 0)
    return taken


def _drawPlayerBar(screen, gs, color, y):
    name = "White" if color == "w" else "Black"
    # avatar: rounded tile with that side's king
    avatar = pg.Rect(BOARD_X, y + 4, 44, 44)
    pg.draw.rect(screen, (88, 85, 80) if color == "w" else (30, 29, 27), avatar, border_radius=4)
    screen.blit(_cache["avatar"][color + "K"], (avatar.x + 4, avatar.y + 4))

    screen.blit(_font(17, bold=True).render(name, True, TEXT), (avatar.right + 12, y + 4))

    # captured pieces + material lead
    taken = _capturedBy(gs.board, color)
    lost = _capturedBy(gs.board, "b" if color == "w" else "w")
    lead = sum(PIECE_VALUE[p[1]] for p in taken) - sum(PIECE_VALUE[p[1]] for p in lost)
    x = avatar.right + 10
    for i, piece in enumerate(taken):
        if i and taken[i - 1][1] != piece[1]:
            x += 6                                  # small gap between groups
        screen.blit(_cache["small"][piece], (x, y + 26))
        x += 13
    if lead > 0:
        screen.blit(_font(14).render(f"+{lead}", True, TEXT_DIM), (x + 14, y + 29))

    # "to move" box on the right, where a clock would usually be
    box = pg.Rect(BOARD_X + BOARD_SIZE - 150, y + 4, 150, 44)
    active = (gs.whiteToMove and color == "w") or (not gs.whiteToMove and color == "b")
    pg.draw.rect(screen, (236, 236, 236) if active else (38, 36, 33), box, border_radius=4)
    if active:
        pg.draw.circle(screen, ACCENT, (box.x + 22, box.centery), 6)
        label = _font(17, bold=True).render("To move", True, (40, 40, 40))
        screen.blit(label, (box.x + 38, box.centery - label.get_height() // 2))


# ---------------------------------------------------------------- side panel
def _layoutPanel():
    x, w = PANEL_X + 20, PANEL_W - 40
    y = PANEL_Y + 112
    _rects["movesTitle"] = y
    _rects["moves"] = pg.Rect(x, y + 28, w, 10 * 26)
    y = _rects["moves"].bottom + 14
    _rects["undo"] = pg.Rect(x, y, w, 44)
    y = _rects["undo"].bottom + 22
    _rects["boardsTitle"] = y
    thumb = (w - 2 * 12) // 3
    _rects["boards"] = [(name, pg.Rect(x + i * (thumb + 12), y + 28, thumb, thumb))
                        for i, name in enumerate(_boardNames[:3])]
    y += 28 + thumb + 34
    _rects["piecesTitle"] = y
    _rects["pieces"] = [(name, pg.Rect(x + i * (thumb + 12), y + 28, thumb, 60))
                        for i, name in enumerate(_pieceSetNames[:3])]


def _drawSectionTitle(screen, text, y):
    screen.blit(_font(15, bold=True).render(text.upper(), True, TEXT_DIM), (PANEL_X + 20, y))


def _drawMoveList(screen, gs):
    area = _rects["moves"]
    pg.draw.rect(screen, (33, 31, 29), area, border_radius=6)
    rows = [gs.moveLog[i:i + 2] for i in range(0, len(gs.moveLog), 2)]
    maxRows = area.height // 26
    first = max(len(rows) - maxRows, 0)               # keep the latest moves in view
    font, bold = _font(15), _font(15, bold=True)
    if not rows:
        msg = font.render("No moves yet", True, TEXT_DIM)
        screen.blit(msg, msg.get_rect(center=area.center))
    for i, pair in enumerate(rows[first:]):
        index = first + i
        rowRect = pg.Rect(area.x, area.y + i * 26, area.width, 26)
        if index % 2:
            pg.draw.rect(screen, PANEL_ROW_ALT, rowRect)
        screen.blit(font.render(f"{index + 1}.", True, TEXT_DIM), (rowRect.x + 12, rowRect.y + 4))
        for j, move in enumerate(pair):
            isLast = index * 2 + j == len(gs.moveLog) - 1
            text = (bold if isLast else font).render(move.getChessNotation(), True, TEXT)
            tx = rowRect.x + 60 + j * 120
            if isLast:
                pg.draw.rect(screen, BUTTON_HOVER, pg.Rect(tx - 6, rowRect.y + 2, text.get_width() + 12, 22),
                             border_radius=4)
            screen.blit(text, (tx, rowRect.y + 4))


def _drawButton(screen, rect, text, hint, mousePos):
    hovered = rect.collidepoint(mousePos)
    pg.draw.rect(screen, BUTTON_HOVER if hovered else BUTTON, rect, border_radius=6)
    pg.draw.line(screen, (30, 29, 27), (rect.x + 4, rect.bottom), (rect.right - 4, rect.bottom), 3)
    label = _font(17, bold=True).render(text, True, TEXT)
    screen.blit(label, label.get_rect(center=rect.center))
    if hint:
        h = _font(13, bold=True).render(hint, True, TEXT_DIM)
        key = pg.Rect(0, 0, h.get_width() + 12, 22)
        key.midright = (rect.right - 12, rect.centery)
        pg.draw.rect(screen, (40, 38, 35), key, border_radius=4)
        screen.blit(h, h.get_rect(center=key.center))


def _drawThemePickers(screen, mousePos):
    _drawSectionTitle(screen, "Board", _rects["boardsTitle"])
    for name, rect in _rects["boards"]:
        if "thumb_" + name not in _cache:
            _cache["thumb_" + name] = _scaled(_boardImages[name], rect.width)
        screen.blit(_cache["thumb_" + name], rect)
        _drawPickerOutline(screen, rect, name == _state["board"], rect.collidepoint(mousePos))
        label = _font(13).render(_prettyName(name), True, TEXT if name == _state["board"] else TEXT_DIM)
        screen.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 6)))

    _drawSectionTitle(screen, "Pieces", _rects["piecesTitle"])
    for name, rect in _rects["pieces"]:
        pg.draw.rect(screen, _cache["lightColor"], rect, border_radius=6)
        key = "pieceThumb_" + name
        if key not in _cache:
            _cache[key] = (_scaled(_pieceSets[name]["wN"], 48), _scaled(_pieceSets[name]["bN"], 48))
        white, black = _cache[key]
        screen.blit(white, (rect.centerx - 46, rect.y + 6))
        screen.blit(black, (rect.centerx - 2, rect.y + 6))
        _drawPickerOutline(screen, rect, name == _state["pieces"], rect.collidepoint(mousePos))
        label = _font(13).render(_prettyName(name), True, TEXT if name == _state["pieces"] else TEXT_DIM)
        screen.blit(label, label.get_rect(midtop=(rect.centerx, rect.bottom + 6)))


def _drawPickerOutline(screen, rect, selected, hovered):
    if selected:
        pg.draw.rect(screen, ACCENT, rect.inflate(8, 8), 3, border_radius=8)
    elif hovered:
        pg.draw.rect(screen, TEXT_DIM, rect.inflate(8, 8), 2, border_radius=8)


def drawPanel(screen, gs, mousePos):
    panel = pg.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H)
    pg.draw.rect(screen, PANEL_BG, panel, border_radius=8)

    screen.blit(_font(24, bold=True).render("Game", True, TEXT), (PANEL_X + 20, PANEL_Y + 20))
    turn = "White" if gs.whiteToMove else "Black"
    pg.draw.circle(screen, (240, 240, 240) if gs.whiteToMove else (20, 20, 20), (PANEL_X + 28, PANEL_Y + 72), 8)
    pg.draw.circle(screen, TEXT_DIM, (PANEL_X + 28, PANEL_Y + 72), 8, 1)
    screen.blit(_font(17).render(f"{turn} to move", True, TEXT), (PANEL_X + 44, PANEL_Y + 62))
    pg.draw.line(screen, BUTTON, (PANEL_X + 20, PANEL_Y + 98), (PANEL_X + PANEL_W - 20, PANEL_Y + 98), 1)

    _drawSectionTitle(screen, "Moves", _rects["movesTitle"])
    _drawMoveList(screen, gs)
    _drawButton(screen, _rects["undo"], "Undo move", "Z", mousePos)
    _drawThemePickers(screen, mousePos)


def drawEndGameText(screen, gs):
    """
    Show a "Checkmate" or "Stalemate" banner over the board when the game is over.
    Params: screen - the window surface; gs - the GameState (reads checkMate / staleMate / whiteToMove).
    How: dims the board with a translucent layer, then draws a centred title and a subtitle saying who won.
    """
    if not (gs.checkMate or gs.staleMate):
        return
    if gs.checkMate:
        title = "Checkmate"
        winner = "Black" if gs.whiteToMove else "White"   # the side to move is the one that got mated
        subtitle = f"{winner} wins"
    else:
        title = "Stalemate"
        subtitle = "Draw"

    shade = pg.Surface(BOARD_RECT.size, pg.SRCALPHA)
    shade.fill((0, 0, 0, 150))
    screen.blit(shade, BOARD_RECT.topleft)

    titleSurf = _font(56, bold=True).render(title, True, TEXT)
    subSurf = _font(24).render(subtitle, True, TEXT_DIM)
    cx, cy = BOARD_RECT.center
    screen.blit(titleSurf, titleSurf.get_rect(center=(cx, cy - 20)))
    screen.blit(subSurf, subSurf.get_rect(center=(cx, cy + 30)))


PROMOTION_PIECES = ["Q", "N", "R", "B"]   # order shown in the picker, nearest the edge first


def _promotionSquares(color, col):
    """
    List the board squares the promotion picker covers.
    Params: color - 'w' or 'b' (the promoting side); col - the promotion file.
    How: starts on the promotion square and runs 4 squares toward the centre (down for white, up for black).
    """
    if color == "w":
        return [(r, col) for r in range(0, 4)]
    return [(r, col) for r in range(7, 3, -1)]


def drawPromotionPicker(screen, color, col):
    """
    Draw the pawn-promotion picker over the board.
    Params: screen - the window surface; color - 'w' or 'b'; col - the column the pawn promotes on.
    How: dims the board, then draws a white card of 4 squares (queen, knight, rook, bishop) dropping from the promotion square, with a hover highlight.
    """
    shade = pg.Surface(BOARD_RECT.size, pg.SRCALPHA)
    shade.fill((0, 0, 0, 110))
    screen.blit(shade, BOARD_RECT.topleft)

    squares = _promotionSquares(color, col)
    top = _squareRect(*min(squares))
    card = pg.Rect(top.x, top.y, CELL_SIZE, CELL_SIZE * len(squares))
    shadow = card.move(0, 4)
    pg.draw.rect(screen, (20, 20, 20), shadow, border_radius=6)
    pg.draw.rect(screen, (250, 250, 250), card, border_radius=6)

    mousePos = pg.mouse.get_pos()
    for (r, c), kind in zip(squares, PROMOTION_PIECES):
        rect = _squareRect(r, c)
        if rect.collidepoint(mousePos):
            pg.draw.rect(screen, (225, 225, 225), rect.inflate(-6, -6), border_radius=6)
        screen.blit(IMAGES[color + kind], rect)


def getPromotionChoice(pos, color, col):
    """
    Work out which piece was clicked in the promotion picker.
    Params: pos - mouse (x, y); color - 'w' or 'b'; col - the promotion column.
    How: matches the click against the picker's 4 squares. Returns 'Q', 'N', 'R' or 'B', or None if the click missed the picker.
    """
    for (r, c), kind in zip(_promotionSquares(color, col), PROMOTION_PIECES):
        if _squareRect(r, c).collidepoint(pos):
            return kind
    return None


# ---------------------------------------------------------------- main entry point
def drawGameState(screen, gs, validMoves=(), sqSelected=()):
    mousePos = pg.mouse.get_pos()
    screen.fill(BG)
    _drawPlayerBar(screen, gs, "b", TOP_BAR_Y)
    drawBoard(screen)
    drawHighlights(screen, gs, sqSelected, mousePos)
    drawPieces(screen, gs.board)
    drawMoveHints(screen, gs, validMoves, sqSelected)
    _drawPlayerBar(screen, gs, "w", BOTTOM_BAR_Y)
    drawPanel(screen, gs, mousePos)
    drawEndGameText(screen, gs)
    _updateCursor(mousePos)
    if pg.display.get_caption()[0] != "Chess":
        pg.display.set_caption("Chess")
