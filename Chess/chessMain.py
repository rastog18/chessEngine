import pygame as pg
from Chess import chessEngine
from pathlib import Path

pg.init()
WIDTH = HEIGHT = 512
DIMENSION = 8
CELL_SIZE = WIDTH // DIMENSION
MAX_FPS = 15
IMAGES = {}

"""
We use this function, to map each piece to its corresponding image.
"""
def loadImages():
    pieces = ["wp", "wR", "wN", "wB", "wQ", "wK", "bp", "bR", "bN", "bB", "bQ", "bK"]
    for piece in pieces:
        IMAGES[piece] = pg.transform.scale(
    pg.image.load(str(Path(__file__).parent / "images" / f"{piece}.png")),
    (int(CELL_SIZE), int(CELL_SIZE))
)

def drawGameState(screen, gs):
    drawBoard(screen)
    drawPieces(screen, gs.board)

"""
I think the funtion will be called after every turn, based on the position of the piece it should update the position
of image on the screen.
"""
def  drawPieces(screen, board):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = board[r][c]
            if piece != "--":
                # Draw this piece's image at its position on the board.
                screen.blit(IMAGES[piece], pg.Rect(c*CELL_SIZE, r*CELL_SIZE, CELL_SIZE, CELL_SIZE))

"""
I think this function should only be called once, to draw the board, once drawn we should ideally resue this.
"""
def drawBoard(screen):
    colors = [pg.Color("White"), pg.Color("light Green")]
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            color =  colors[(r+c) % 2 == 0]
            pg.draw.rect(screen, color, pg.Rect(c*CELL_SIZE, r*CELL_SIZE, CELL_SIZE, CELL_SIZE))



def main():
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    clock = pg.time.Clock()
    screen.fill(pg.Color("white"))
    gs = chessEngine.GameState()
    validMoves = gs.getValidMoves()
    moveMade = False
    loadImages()
    running = True
    sqSeleceted = () # stores the (x,y) of the LAST square selected
    playerClicks = []
    while running:
        for e in pg.event.get():
            if e.type == pg.QUIT:
                running = False
            # mouse handlers
            elif e.type == pg.MOUSEBUTTONDOWN:
                location = pg.mouse.get_pos() # the (x,y) of the mouse
                row = location[1]//CELL_SIZE
                col = location[0]//CELL_SIZE
                if sqSeleceted == (row, col): # unselct the piece
                    sqSeleceted = ()
                    playerClicks = []
                else:
                    sqSeleceted = (row, col)
                    playerClicks.append(sqSeleceted)
                if len(playerClicks) == 2: # we need to make a move
                    # upadte the board
                    # deraw the two clicked cells
                    move = chessEngine.Move(playerClicks[0], playerClicks[1], gs.board)
                    if move in validMoves:
                        print(move.getChessNotation)
                        gs.makeMove(move)
                        moveMade = True

                    sqSeleceted = ()
                    playerClicks = []
            # key ahndlers
            elif e.type == pg.KEYDOWN:
                if e.key == pg.K_z: 
                    gs.undoMove()
                    moveMade = True
                    
        if moveMade:
            validMoves = gs.getValidMoves()

        drawGameState(screen, gs)
        clock.tick(MAX_FPS)
        pg.display.flip()

if __name__ == "__main__":
    main()
