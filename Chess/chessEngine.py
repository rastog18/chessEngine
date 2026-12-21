class GameState:
    def __init__(self):
        # This is 8x8 chess board.
        # the chess pieces are represented by two letters the first represents the color the second the actual piece. "--" represents an empty cell.
        self.board = [
            ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
            ["bp", "bp", "bp", "bp", "bp", "bp", "bp", "bp"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["wp", "wp", "wp", "wp", "wp", "wp", "wp", "wp"],
            ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]]
        self.whiteToMove = True
        self.moveLog = []
        self.whoToMove = {1 : "w", 0:  "b"}
    """
    Takes the Move as a parameter, and executes, this does not work for castling, pawn promotion or en-passant
    """
    def makeMove(self, move):
        if move.pieceMoved[0] == self.whoToMove[self.whiteToMove]:
            self.board[move.startRow][move.startCol] = "--"
            self.board[move.endRow][move.endCol] = move.pieceMoved
            self.moveLog.append(move)
            self.whiteToMove = not self.whiteToMove

    def undoMove(self):
        if len(self.moveLog) >= 1:
            move = self.moveLog.pop()
            self.board[move.endRow][move.endCol] = "--"
            self.board[move.startRow][move.startCol] = move.pieceMoved
            self.whiteToMove = not self.whiteToMove
    """
    All moves considering checks
    """
    def getValidMoves(self):
        return self.getAllPossibleMoves

    """
    All possible moves
    """
    def getAllPossibleMoves(self):
        moves = []
        for row in range(len(self.board)):
            for col in range(len(self.board[row])):
                if self.board[row][col] != "--" and self.board[row][col][0] == self.whoToMove[self.whiteToMove]:
                    piece = self.board[row][col][1]
                    if piece == "p":
                        self.getPawnMoves(row, col, moves)
                    elif piece == "R":
                        self.getRookMoves(row, col, moves)
                    elif piece == "N":
                        self.getKnightMoves(row, col, moves)
                    elif piece == "B":
                        self.getBishopMoves(row, col, moves)
                    elif piece == "Q":
                        self.getQueenMoves(row, col, moves)
                    elif piece == "K":
                        self.getKingMoves(row, col, moves)
        return moves
    """
    Gets all psssible moves for the selected piece
    """
    def getPawnMoves(self, r, c, moves):
        pass
    def getRookMoves(self, r, c, moves):
        pass
    def getKnightMoves(self, r, c, moves):
        pass
    def getBishopMoves(self, r, c, moves):
        pass
    def getQueenMoves(self, r, c, moves):
        pass
    def getKingMoves(self, r, c, moves):
        pass
    

class Move():
    ranksToRows = {"1": 7, "2": 6, "3": 5, "4": 4,
               "5": 3, "6": 2, "7": 1, "8": 0}
    rowsToRanks = {v: k for k, v in ranksToRows.items()}

    filesToCols = {"a": 0, "b": 1, "c": 2, "d": 3,
                "e": 4, "f": 5, "g": 6, "h": 7}
    colsToFiles = {v: k for k, v in filesToCols.items()}

    """
    1) Should we not add pieceName in the moveID as well ?
    2) BUG: when a pawn captures a new piece, undo doesn't get the pawn back
    """
    def __init__(self, start_sq, end_sq, board):
        self.startRow = start_sq[0]
        self.startCol = start_sq[1]
        self.endRow = end_sq[0]
        self.endCol = end_sq[1]
        self.pieceMoved = board[self.startRow][self.startCol]
        self.pieceCaptured = board[self.endRow][self.endCol]
        self.moveID = self.startRow * 1000 + self.startCol * 100 + self.endRow * 10 + self.endCol

    def __eq__(self, other):
        if isinstance(other, Move):
            return other.moveID == self.moveID
        return False
    def getChessNotation(self):
        return self.getRankFile(self.startRow, self.startCol) + self.getRankFile(self.endRow, self.endCol)
    
    def getRankFile(self, r, c):
        return self.colsToFiles[c] + self.rowsToRanks[r]




        