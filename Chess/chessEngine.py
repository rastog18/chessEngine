class GameState:
    ROOK_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))  # up, down, left, right
    KNIGHT_DIRECTIONS = ((-2, -1), (-2, 1), (-1, 2), (1, -2), (-1, -2), (1, 2), (2, 1), (2, -1))
    BISHOP_DIRECTIONS = ((1,1), (-1,-1), (1,-1), (-1,1))
    KING_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1), (1,1), (-1,1), (-1,-1),(1,-1))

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
        self.whiteKingLocation = (7,4)
        self.blackKingLocation = (0,4)
        self.checkMate = False
        self.staleMate = False
        self.pins = {}
        self.checks = [] 
        self.isInCheck = False
    """
    Takes the Move as a parameter, and executes, this does not work for castling, pawn promotion or en-passant
    """
    def makeMove(self, move):
        if move.pieceMoved[0] == self.whoToMove[self.whiteToMove]:
            self.board[move.startRow][move.startCol] = "--"
            self.board[move.endRow][move.endCol] = move.pieceMoved
            self.moveLog.append(move)
            self.whiteToMove = not self.whiteToMove
            if move.pieceMoved == "wK":
                self.whiteKingLocation = (move.endRow, move.endCol)
            elif move.pieceMoved == "bK":
                self.blackKingLocation = (move.endRow, move.endCol)


    def undoMove(self):
        if len(self.moveLog) >= 1:
            move = self.moveLog.pop()
            self.board[move.endRow][move.endCol] = move.pieceCaptured
            self.board[move.startRow][move.startCol] = move.pieceMoved
            self.whiteToMove = not self.whiteToMove
            if move.pieceMoved == "wK":
                self.whiteKingLocation = (move.startRow, move.startCol)
            elif move.pieceMoved == "bK":
                self.blackKingLocation = (move.startRow, move.startCol)

    def advancedGetValidMoves(self):
        self.checks, self.pins, self.isInCheck = self.checkForPinsAndChecks()
        if self.whiteToMove:
            kingRow = self.whiteKingLocation[0]
            kingCol = self.whiteKingLocation[1]
        else:
            kingRow = self.blackKingLocation[0]
            kingCol = self.blackKingLocation[1]

        if self.isInCheck:
            if len(self.checks) == 1: # if only check is there then we can block it or move king or capture piece
                moves = self.getAllPossibleMoves()
                

        else:
            moves = self.getAllPossibleMoves()

        return moves
        


    def helpFindRBQChecks(self, directions, case, kR, kC, enemyColor, ownColor, maxDist=7):
        checks, pins, isInCheck = [], {}, False
        oppAttackPiece = {
            0: {enemyColor+"R", enemyColor+"Q"},
            1: {enemyColor+"B", enemyColor+"Q"},
            2: {enemyColor+"p"},
            3: {enemyColor+"K"},
            4: {enemyColor+"N"},
        }[case]
        for dr, dc in directions:
            posPin = () # possible pinned friendly piece
            for dist in range(1, maxDist+1):
                row, col = kR + dr * dist, kC + dc * dist
        
                if not (0 <= row < 8 and 0 <= col < 8):
                    break  # off the board
        
                piece = self.board[row][col]
                if piece in oppAttackPiece:
                    if len(posPin) == 0: #no pin found so its a check
                        checks.append((row, col, dr, dc))
                        isInCheck = True
                        break
                    else: # pin was found so its a pin
                        pins[posPin] = (dr, dc)
                        break

                elif piece[0] == enemyColor:
                    break

                elif piece[0] == ownColor:
                    if len(posPin) != 0: # two consecutive white pieces found in the same dir, pin not possible
                        break
                    posPin = (row, col)
        return checks, pins, isInCheck

    def checkForPinsAndChecks(self):
        kR, kC = self.whiteKingLocation if self.whiteToMove else self.blackKingLocation
        enemyColor = self.whoToMove[not self.whiteToMove]
        ownColor = self.whoToMove[self.whiteToMove]
        checks, pins, isInCheck = [], {}, False

        #1 check for knightPositions from king - ((-2, -1), (-2, 1), (-1, 2), (1, -2), (-1, -2), (1, 2), (2, 1), (2, -1))
        tC, tP, iC = self.helpFindRBQChecks(self.KNIGHT_DIRECTIONS, 4, kR, kC, enemyColor, ownColor, 1)
        isInCheck = iC or isInCheck
        pins |= tP
        checks.extend(tC)
        
        #2 check for rookPosition from king - ((-1, 0), (1, 0), (0, -1), (0, 1))
        tC, tP, iC = self.helpFindRBQChecks(self.ROOK_DIRECTIONS, 0, kR, kC, enemyColor, ownColor)
        isInCheck = iC or isInCheck
        pins |= tP
        checks.extend(tC)

        #3 check for bishopPosition from king - ((1,1), (-1,-1), (1,-1), (-1,1))
        tC, tP, iC = self.helpFindRBQChecks(self.BISHOP_DIRECTIONS, 1, kR, kC, enemyColor, ownColor)
        isInCheck = iC or isInCheck
        pins |= tP
        checks.extend(tC)

        #4 check for bishopPosition - 2 from king for existence of oppPawns
        if self.whiteToMove:
            tC, tP, iC = self.helpFindRBQChecks(((-1,1), (-1,-1)), 2, kR, kC, enemyColor, ownColor, 1)
        else:
            tC, tP, iC = self.helpFindRBQChecks(((1,1), (1,-1)), 2, kR, kC, enemyColor, ownColor, 1)
        isInCheck = iC or isInCheck
        pins |= tP
        checks.extend(tC)

        #5 check for opponent King
        tC, tP, iC = self.helpFindRBQChecks(self.KING_DIRECTIONS, 3, kR, kC, enemyColor, ownColor, 1)
        isInCheck = iC or isInCheck
        pins |= tP
        checks.extend(tC)
        #  for step 2, 3
        #   - if we enounter a oppAttack piece its a check
        #   - if we encounter a oppNonAttack piece ignore searching that direction
        #   - if we enocounter a white piece:
        #       - if we encounter a oppAttack piece in the same direction the piece is pinned
        #       - if we encounter a oppNonAttack or white piece then ignore it

        return checks, pins, isInCheck
    """
    All moves considering checks
    """
    def getValidMoves(self):
        # 1) generate all possible moves
        moves = self.getAllPossibleMoves()

        # 2) for each move, make the move
        for i in range(len(moves)-1, -1, -1): # when removing from a list while iterating always go backward
            # 3) generate opponent's moves, 
            # 4) for each of the oponents' move see if they attack your king (ig without capturing a piece)            
            # 5) if they do attack your king its not a valid move

            self.makeMove(moves[i])
            self.whiteToMove = not self.whiteToMove
            if self.inCheck():
                moves.remove(moves[i])
            self.whiteToMove = not self.whiteToMove
            self.undoMove()
        if len(moves) == 0:
            if self.inCheck():
                self.checkMate = True
            else:
                self.staleMate = True
        else:
            self.checkMate = False
            self.checkMate = False
        return moves

    """
    Determines if the urrent player is in check
    """
    def inCheck(self):
        if self.whiteToMove:
            return self.squareUnderAttack(self.whiteKingLocation[0], self.whiteKingLocation[1])
        else:
            return self.squareUnderAttack(self.blackKingLocation[0], self.blackKingLocation[1])


    def squareUnderAttack(self, r, c):
        self.whiteToMove = not self.whiteToMove # switch to opponent's turn
        oppMoves = self.getAllPossibleMoves() # generate all possible moves for the opponent
        self.whiteToMove = not self.whiteToMove # switch back to your own turn
        for move in oppMoves:
            if move.endRow == r and move.endCol == c:
                return True
        return False
        pass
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
        piecePinned = True if (r,c) in self.pins else False
        pinDirection = self.pins.get((r,c), ())
    
        d = -1 if self.whiteToMove else 1           # white moves up, black moves down
        startRow = 6 if self.whiteToMove else 1
        enemyColor = "b" if self.whiteToMove else "w"
    
        if not piecePinned or pinDirection in {(-1,0), (1,0)}:
            if self.board[r+d][c] == "--": # the cell infront of pawn is empty
                if r == startRow and self.board[r+2*d][c] == "--":
                    moves.append(Move((r,c), (r+2*d,c), self.board)) # double push in first turn
                moves.append(Move((r,c), (r+d,c), self.board)) # single push
        if (not piecePinned or pinDirection == (d, -1)) and c-1 >= 0 and self.board[r+d][c-1][0] == enemyColor:
            moves.append(Move((r,c), (r+d, c-1), self.board)) # capture left
        if (not piecePinned or pinDirection == (d, 1)) and c+1 < len(self.board) and self.board[r+d][c+1][0] == enemyColor:
            moves.append(Move((r,c), (r+d, c+1), self.board)) # capture right


    """
    If the piece is pinned we can not move it at all
    """
    def getKnightMoves(self, r, c, moves):
        piecePinned = True if (r,c) in self.pins else False

        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.KNIGHT_DIRECTIONS:
            row, col = r + dr, c + dc

            if 0 <= row < 8 and 0 <= col < 8 and self.board[row][col][0] != ownColor and not piecePinned:
                moves.append(Move((r, c), (row, col), self.board))


    def getMovesHelper(self, r, c, directions, moves):
        piecePinned = True if (r,c) in self.pins else False
        pinDirection = self.pins.get((r,c), ())

        ownColor = self.whoToMove[self.whiteToMove]
        
        for dr, dc in directions:
            for dist in range(1, 8):
                row, col = r + dr * dist, c + dc * dist

                if not (0 <= row < 8 and 0 <= col < 8):
                    break  # off the board

                target = self.board[row][col]
                if target != "--" and target[0] == ownColor:
                    break  # blocked by own piece

                if not piecePinned or pinDirection == (dr, dc) or pinDirection == (-dr, -dc):
                    moves.append(Move((r, c), (row, col), self.board))

                if target != "--":
                    break  # captured an enemy piece, can't go past it

    def getRookMoves(self, r, c, moves):
        self.getMovesHelper(r, c, self.ROOK_DIRECTIONS, moves)
    
    def getBishopMoves(self, r, c, moves):
        self.getMovesHelper(r,c, self.BISHOP_DIRECTIONS, moves)

    def getQueenMoves(self, r, c, moves):
        self.getMovesHelper(r,c, self.ROOK_DIRECTIONS + self.BISHOP_DIRECTIONS, moves)

    """
    For kings, we make a move then run checkForChecks if not valid then remove the move
    """
    def getKingMoves(self, r, c, moves):
        temp = []
        ownColor = self.whoToMove[self.whiteToMove]
        for dr,dc in self.KING_DIRECTIONS:
            row, col = r + dr, c + dc
            if not (0 <= row < 8 and 0 <= col < 8):
                continue
            target = self.board[row][col]
            if target != "--" and target[0] == ownColor:
                continue  # blocked by own piece
                    
            temp.append(Move((r, c), (row, col), self.board))

        for i in range(len(temp)-1, -1, -1):
            self.makeMove(temp[i])
            self.whiteToMove = not self.whiteToMove
            _,_, isInCheck = self.checkForPinsAndChecks()
            self.whiteToMove = not self.whiteToMove
            if isInCheck:
                temp.pop(i)
            self.undoMove()
        moves.extend(temp)

    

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




        