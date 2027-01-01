import pygame as pg
from Chess import chessEngine
from Chess import chessUI

pg.init()
pg.mixer.init()

WIDTH, HEIGHT = chessUI.WINDOW_WIDTH, chessUI.WINDOW_HEIGHT
DIMENSION = chessUI.DIMENSION
CELL_SIZE = chessUI.CELL_SIZE
MAX_FPS = 15
moveSoundEffect = pg.mixer.Sound("Chess/sounds/move-self.mp3")
checkSoundEffect = pg.mixer.Sound("Chess/sounds/move-check.mp3")
startSoundEffect = pg.mixer.Sound("Chess/sounds/game-start.mp3")
illegalSoundEffect = pg.mixer.Sound("Chess/sounds/illegal.mp3")
captureSoundEffect = pg.mixer.Sound("Chess/sounds/capture.mp3")

def main():
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    startSoundEffect.play()

    clock = pg.time.Clock()
    screen.fill(pg.Color("white"))
    gs = chessEngine.GameState()
    validMoves = gs.advancedGetValidMoves()
    moveMade = False
    pieceCaptured = False
    chessUI.loadImages()
    running = True
    sqSeleceted = () # stores the (x,y) of the LAST square selected
    playerClicks = []
    while running:
        for e in pg.event.get():
            if e.type == pg.QUIT:
                running = False
            elif chessUI.handleEvent(e): # clicks on the side panel / outside the board
                pass
            # mouse handlers
            elif e.type == pg.MOUSEBUTTONDOWN:
                if gs.pawnPromotion:
                    last = gs.moveLog[-1]
                    choice = chessUI.getPromotionChoice(e.pos, last.pieceMoved[0], last.endCol)
                    if choice:
                        gs.promotePawn(last.endRow, last.endCol, last.pieceMoved[0] + choice)
                        moveMade = True
                    continue
                location = pg.mouse.get_pos() # the (x,y) of the mouse
                row, col = chessUI.getSquareUnderMouse(location)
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
                    for validMove in validMoves:
                        if move == validMove:
                            gs.makeMove(validMove)
                            moveMade = True
                            pieceCaptured = False if validMove.pieceCaptured == "--" else True
                            sqSeleceted = ()
                            playerClicks = []
                            break
                    else:
                        illegalSoundEffect.set_volume(0.2)
                        illegalSoundEffect.play()
                        playerClicks = [sqSeleceted]
            # key ahndlers
            elif e.type == pg.KEYDOWN:
                if e.key == pg.K_z: 
                    gs.undoMove()
                    moveMade = True

        if moveMade:
            validMoves = gs.advancedGetValidMoves()
            if gs.isInCheck:              
                checkSoundEffect.play()
            elif pieceCaptured:
                captureSoundEffect.play()
            else:
                moveSoundEffect.play()
            pieceCaptured = False
            moveMade = False

        chessUI.drawGameState(screen, gs, validMoves, sqSeleceted)
        if gs.pawnPromotion: # draw the picker on top of the board, every frame until a piece is chosen
            last = gs.moveLog[-1]
            chessUI.drawPromotionPicker(screen, last.pieceMoved[0], last.endCol)
        clock.tick(MAX_FPS)
        pg.display.flip()

if __name__ == "__main__":
    main()
