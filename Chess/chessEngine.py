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
        self.moveFunction = {
            'p' : self.getPawnMoves,
            'R' : self.getRookMoves,
            'N' : self.getKnightMoves,
            'B' : self.getBishopMoves,
            'Q' : self.getQueenMoves,
            'K' : self.getKingMoves,
        }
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
        return self.getAllPossibleMoves()

    """
    All possible moves
    """
    def getAllPossibleMoves(self):
        moves = []
        for row in range(len(self.board)):
            for col in range(len(self.board[row])):
                if self.board[row][col] != "--" and self.board[row][col][0] == self.whoToMove[self.whiteToMove]:
                    piece = self.board[row][col][1]
                    self.moveFunction[piece](row, col, moves)
        return moves
    """
    Gets all psssible moves for the selected piece = pawn
    """
    def getPawnMoves(self, r, c, moves):
        if self.whiteToMove:
            if self.board[r-1][c] == "--": # the cell infront of pawn is empty
                if r == 6 and self.board[r-2][c] == "--":
                    moves.append(Move((r,c), (r-2,c), self.board))
                moves.append(Move((r,c), (r-1,c), self.board))
            if c-1 >= 0 and self.board[r-1][c-1][0] == "b":
                moves.append(Move((r,c), (r-1, c-1), self.board))
            if c+1 < len(self.board) and self.board[r-1][c+1][0] == "b":
                            moves.append(Move((r,c), (r-1, c+1), self.board))
        else:
            if self.board[r+1][c] == "--": # black's turn to move and it moves Down
                if r == 1 and self.board[r+2][c] == "--":
                    moves.append(Move((r,c), (r+2, c), self.board))
                moves.append(Move((r,c), (r+1, c), self.board))
                if c-1 >= 0 and self.board[r+1][c-1][0] == "w":
                    moves.append(Move((r,c), (r+1, c-1), self.board))
                if c+1 < len(self.board) and self.board[r+1][c+1][0] == "w":
                    moves.append(Move((r,c), (r+1, c+1), self.board))

    ROOK_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))  # up, down, left, right
    def getRookMoves(self, r, c, moves):
        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.ROOK_DIRECTIONS:
            for dist in range(1, 8):
                row, col = r + dr * dist, c + dc * dist

                if not (0 <= row < 8 and 0 <= col < 8):
                    break  # off the board

                target = self.board[row][col]
                if target != "--" and target[0] == ownColor:
                    break  # blocked by own piece

                moves.append(Move((r, c), (row, col), self.board))

                if target != "--":
                    break  # captured an enemy piece, can't go past it

    KNIGHT_DIRECTIONS = ((-2, -1), (-2, 1), (-1, 2), (1, -2), (-1, -2), (1, 2), (2, 1), (2, -1))
    def getKnightMoves(self, r, c, moves):
        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.KNIGHT_DIRECTIONS:
            row, col = r + dr, c + dc

            if 0 <= row < 8 and 0 <= col < 8 and self.board[row][col][0] != ownColor:
                moves.append(Move((r, c), (row, col), self.board))

    BISHOP_DIRECTIONS = ((1,1), (-1,-1), (1,-1), (-1,1))
    def getBishopMoves(self, r, c, moves):
        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.BISHOP_DIRECTIONS:
            for dist in range(1, 8):
                row, col = r + dr*dist, c + dc*dist

                if not (0 <= row < 8 and 0 <= col < 8):
                    break  # off the board

                target = self.board[row][col]
                if target != "--" and target[0] == ownColor:
                    break  # blocked by own piece
                
                moves.append(Move((r, c), (row, col), self.board))
                
                if target != "--":
                    break  # captured an enemy piece, can't go past it

    def getQueenMoves(self, r, c, moves):
        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.ROOK_DIRECTIONS + self.BISHOP_DIRECTIONS:
            for dist in range(1, 8):
                row, col = r + dr * dist, c + dc * dist
        
                if not (0 <= row < 8 and 0 <= col < 8):
                    break  # off the board
    
                target = self.board[row][col]
                if target != "--" and target[0] == ownColor:
                    break  # blocked by own piece
        
                moves.append(Move((r, c), (row, col), self.board))
        
                if target != "--":
                    break  # captured an enemy piece, can't go past it

    def getKingMoves(self, r, c, moves):
        ownColor = self.whoToMove[self.whiteToMove]
        for dr,dc in self.ROOK_DIRECTIONS:
            row, col = r + dr, c + dc
            if not (0 <= row < 8 and 0 <= col < 8):
                continue
            target = self.board[row][col]
            if target != "--" and target[0] == ownColor:
                continue  # blocked by own piece
                    
            moves.append(Move((r, c), (row, col), self.board))

    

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




        