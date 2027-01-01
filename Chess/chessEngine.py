class GameState:
    ROOK_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))  # up, down, left, right
    KNIGHT_DIRECTIONS = ((-2, -1), (-2, 1), (-1, 2), (1, -2), (-1, -2), (1, 2), (2, 1), (2, -1))
    BISHOP_DIRECTIONS = ((1,1), (-1,-1), (1,-1), (-1,1))
    KING_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1), (1,1), (-1,1), (-1,-1),(1,-1))

    def __init__(self):
        """
        Set up the starting position and game state.
        Params: none.
        How: builds the 8x8 board, maps piece letters to move functions, and initialises turn, move log, king locations, pins and checks.
        """
        # This is 8x8 chess board.
        # the chess pieces are represented by two letters the first represents the color the second the actual piece. "--" represents an empty cell.
        # self.board = [
        #     ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
        #     ["bp", "bp", "bp", "bp", "bp", "bp", "bp", "bp"],
        #     ["--", "--", "--", "--", "--", "--", "--", "--"],
        #     ["--", "--", "--", "--", "--", "--", "--", "--"],
        #     ["--", "--", "--", "--", "--", "--", "--", "--"],
        #     ["--", "--", "--", "--", "--", "--", "--", "--"],
        #     ["wp", "wp", "wp", "wp", "wp", "wp", "wp", "wp"],
        #     ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]]
        self.board = [
                    ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
                    ["bp", "bp", "bp", "bp", "bp", "bp", "bp", "bp"],
                    ["--", "--", "--", "--", "--", "--", "--", "--"],
                    ["--", "--", "--", "--", "wp", "--", "--", "--"],
                    ["--", "--", "--", "--", "wK", "--", "--", "--"],
                    ["--", "--", "--", "--", "--", "--", "--", "--"],
                    ["wp", "wp", "wp", "wp", "--", "wp", "wp", "wp"],
                    ["wR", "wN", "wB", "wQ", "--", "wB", "wN", "wR"]]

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
        # find the kings on the board, so test positions work without editing these by hand
        # self.whiteKingLocation = (7,4)
        # self.blackKingLocation = (0,4)
        self.whiteKingLocation = next((r, c) for r in range(8) for c in range(8) if self.board[r][c] == "wK")
        self.blackKingLocation = next((r, c) for r in range(8) for c in range(8) if self.board[r][c] == "bK")
        self.checkMate = False
        self.staleMate = False
        self.pins = {}
        self.checks = [] 
        self.isInCheck = False
        self.pawnPromotion = False
        self.canDoEnPassant = False
        self.pawnForEnPassant = ()

    def promotePawn(self, r, c, piece):
        self.board[r][c] = piece
        self.pawnPromotion = False

    def makeMove(self, move):
        """
        Play a move on the board (no castling, promotion or en passant yet).
        Params: move - the Move to play.
        How: if the piece belongs to the side to move, empties the start square, places the piece on the end square, logs the move, switches turn and updates the king location.
        """
        if move.pieceMoved[0] == self.whoToMove[self.whiteToMove]:
            self.canDoEnPassant = False
            self.pawnForEnPassant = ()
            self.board[move.startRow][move.startCol] = "--"
            self.board[move.endRow][move.endCol] = move.pieceMoved
            self.moveLog.append(move)
            self.whiteToMove = not self.whiteToMove
            if move.enPassRow != -1:
                self.board[move.enPassRow][move.enPassCol] = "--"
            if move.pieceMoved == "wK":
                self.whiteKingLocation = (move.endRow, move.endCol)
            elif move.pieceMoved == "bK":
                self.blackKingLocation = (move.endRow, move.endCol)
            if move.pieceMoved[1] == "p" and move.endRow in (0, 7):
                self.pawnPromotion = True
            if move.pieceMoved[1] == "p" and abs(move.startRow - move.endRow) > 1:
                self.canDoEnPassant = True
                self.pawnForEnPassant = (move.endRow, move.endCol)

    def undoMove(self):
        """
        Take back the last move played.
        Params: none.
        How: pops the last move from moveLog, restores the moved and captured pieces, switches turn back and restores the king location.
        """
        if len(self.moveLog) >= 1:
            move = self.moveLog.pop()

            # handling en passantwha
            if move.enPassRow != -1:
                self.board[move.enPassRow][move.enPassCol] = self.whoToMove[self.whiteToMove] + "p"
            self.canDoEnPassant, self.pawnForEnPassant = False, ()
            if self.moveLog:           # rebuild the en passant state from the previous move
                prev = self.moveLog[-1]
                if prev.pieceMoved[1] == "p" and abs(prev.startRow - prev.endRow) == 2:
                    self.canDoEnPassant, self.pawnForEnPassant = True, (prev.endRow, prev.endCol)   
            
            
            # for en passant, pieceCaptured is the pawn beside us (already put back above), so the landing square was empty
            self.board[move.endRow][move.endCol] = "--" if move.enPassRow != -1 else move.pieceCaptured
            self.board[move.startRow][move.startCol] = move.pieceMoved
            self.whiteToMove = not self.whiteToMove

            if move.pieceMoved[1] == "p" and move.endRow in (0, 7):
                self.pawnPromotion = False # the promoting pawn went back, so no promotion is pending
            if move.pieceMoved == "wK":
                self.whiteKingLocation = (move.startRow, move.startCol)
            elif move.pieceMoved == "bK":
                self.blackKingLocation = (move.startRow, move.startCol)

    def advancedGetValidMoves(self):
        """
        Generate all legal moves for the side to move, using pins and checks.
        Params: none.
        How: computes checks and pins once; if not in check returns all moves, if in single check keeps only king moves and moves that block or capture the checker, if in double check only king moves.
        """
        self.checks, self.pins, self.isInCheck = self.checkForPinsAndChecks()
        moves = []
        if self.whiteToMove:
            kingRow = self.whiteKingLocation[0]
            kingCol = self.whiteKingLocation[1]
        else:
            kingRow = self.blackKingLocation[0]
            kingCol = self.blackKingLocation[1]

        if self.isInCheck:
            if len(self.checks) == 1: # if only check is there then we can block it or move king or capture piece
                moves = self.getAllPossibleMoves()
                for check in self.checks:
                    checkRow = check[0]
                    checkCol = check[1]
                    checkPiece = self.board[checkRow][checkCol]
                    validSquares = set() # where a piece can be moved since the king is in check

                    if checkPiece[1] == "N":
                        # since a knight's check is unblocakbale, we either move the king or capture it
                        validSquares = {(checkRow, checkCol)}
                    else:
                        for i in range(1, 8):
                            validSquare = (kingRow + i*check[2], kingCol + i*check[3])
                            validSquares.add(validSquare)
                            if validSquare == (checkRow, checkCol):
                                break
                    # if a move executed is not in the validSquares then remove it
                    for i in range(len(moves)-1, -1, -1):
                        # an en passant move that captures the checking pawn is kept, even though it lands on a different square
                        if (moves[i].pieceMoved[1] != "K" and (moves[i].endRow, moves[i].endCol) not in validSquares): # If it is king move, then the check is already avoided
                            if not (moves[i].enPassRow == checkRow and moves[i].enPassCol == checkCol):
                                moves.remove(moves[i])
            else: # double check the king must move
                self.getKingMoves(kingRow, kingCol, moves)

        else: # else all moves expect pinned moves are possible
            moves = self.getAllPossibleMoves()
        self.checkMate = self.staleMate = False
        if len(moves) == 0:
            if self.isInCheck:
                self.checkMate = True
            else:
                self.staleMate = True
        return moves

    def checkEnPassantPin(self, move):
        """
        Tell whether an en passant capture would leave the own king in check along its row.
        Params: move - the Move to test.
        How: en passant removes two pawns from one row at once, which normal pin detection can't see. If the king is on that row, walks from the king toward the pawns, skipping both, and returns True if the first piece found is an enemy rook or queen.
        """
        # check if the move is enPassant - else return False
        if move.enPassRow == -1:
            return False

        if self.whiteToMove:
            kingRow, kingCol = self.whiteKingLocation
        else:
            kingRow, kingCol = self.blackKingLocation

        # only a king on the pawns' row can be exposed; column and diagonal pins are already caught by self.pins
        if kingRow != move.startRow:
            return False

        enemyColor = self.whoToMove[not self.whiteToMove]
        d = 1 if move.startCol > kingCol else -1    # direction from the king toward the pawns
        c = kingCol + d
        while 0 <= c < 8:
            if c not in (move.startCol, move.enPassCol):   # pretend both pawns are already gone
                piece = self.board[kingRow][c]
                if piece != "--":
                    return piece in (enemyColor + "R", enemyColor + "Q")
            c += d
        return False
    
    def helpFindRBQChecks(self, directions, case, kR, kC, enemyColor, ownColor, maxDist=7):
        """
        Find checks and pins against the king from one kind of attacker.
        Params: directions - (dr, dc) steps to scan; case - attacker set (0 rook/queen, 1 bishop/queen, 2 pawn, 3 king, 4 knight); kR, kC - king square; enemyColor, ownColor - 'w'/'b'; maxDist - squares to scan per direction.
        How: walks out from the king in each direction; an attacker with no own piece in between is a check, with exactly one own piece in between it pins that piece. Returns (checks, pins, isInCheck).
        """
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
        """
        Find every check and pin against the king of the side to move.
        Params: none.
        How: calls helpFindRBQChecks for knights, rooks/queens, bishops/queens, pawns and the enemy king, and merges the results. Returns (checks, pins, isInCheck).
        """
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
    
    def getValidMoves(self):
        """
        Generate all legal moves the slow way, and set checkmate/stalemate.
        Params: none.
        How: makes each possible move, removes it if it leaves the own king in check, then undoes it.
        """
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

    def inCheck(self):
        """
        Tell whether the side to move is in check.
        Params: none.
        How: asks squareUnderAttack about the current king's square.
        """
        if self.whiteToMove:
            return self.squareUnderAttack(self.whiteKingLocation[0], self.whiteKingLocation[1])
        else:
            return self.squareUnderAttack(self.blackKingLocation[0], self.blackKingLocation[1])

    def squareUnderAttack(self, r, c):
        """
        Tell whether the opponent attacks a square.
        Params: r, c - the square to test.
        How: generates all the opponent's possible moves and checks whether any ends on (r, c).
        """
        self.whiteToMove = not self.whiteToMove # switch to opponent's turn
        oppMoves = self.getAllPossibleMoves() # generate all possible moves for the opponent
        self.whiteToMove = not self.whiteToMove # switch back to your own turn
        for move in oppMoves:
            if move.endRow == r and move.endCol == c:
                return True
        return False

    def getAllPossibleMoves(self):
        """
        Generate all moves for the side to move.
        Params: none.
        How: loops over the board and calls the move function for each piece of the side to move. Returns the list of moves.
        """
        moves = []
        for row in range(len(self.board)):
            for col in range(len(self.board[row])):
                if self.board[row][col] != "--" and self.board[row][col][0] == self.whoToMove[self.whiteToMove]:
                    piece = self.board[row][col][1]
                    self.moveFunction[piece](row, col, moves)
        return moves
    
    def getPawnMoves(self, r, c, moves):
        """
        Add the pawn's moves to moves.
        Params: r, c - pawn square; moves - list to add to.
        How: adds single/double pushes if unpinned or pinned vertically, and diagonal captures if unpinned or pinned along that diagonal.
        """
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
        if self.canDoEnPassant and not piecePinned:
            er, ec = self.pawnForEnPassant # the pawn that just moved two squares
            if er == r and abs(ec - c) == 1:
                move = Move((r,c), (r+d, ec), self.board, er, ec)
                if not self.checkEnPassantPin(move): # skip it if removing both pawns exposes the king along the row
                    moves.append(move)

    def getKnightMoves(self, r, c, moves):
        """
        Add the knight's moves to moves.
        Params: r, c - knight square; moves - list to add to.
        How: tries all 8 knight jumps onto empty or enemy squares; a pinned knight gets no moves.
        """
        piecePinned = True if (r,c) in self.pins else False

        ownColor = self.whoToMove[self.whiteToMove]

        for dr, dc in self.KNIGHT_DIRECTIONS:
            row, col = r + dr, c + dc

            if 0 <= row < 8 and 0 <= col < 8 and self.board[row][col][0] != ownColor and not piecePinned:
                moves.append(Move((r, c), (row, col), self.board))

    def getMovesHelper(self, r, c, directions, moves):
        """
        Add sliding moves (rook, bishop or queen) to moves.
        Params: r, c - piece square; directions - (dr, dc) steps to slide in; moves - list to add to.
        How: slides in each direction until the edge, an own piece, or a captured enemy piece; a pinned piece only moves along its pin line.
        """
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
        """
        Add the rook's moves to moves.
        Params: r, c - rook square; moves - list to add to.
        How: calls getMovesHelper with the 4 straight directions.
        """
        self.getMovesHelper(r, c, self.ROOK_DIRECTIONS, moves)
    
    def getBishopMoves(self, r, c, moves):
        """
        Add the bishop's moves to moves.
        Params: r, c - bishop square; moves - list to add to.
        How: calls getMovesHelper with the 4 diagonal directions.
        """
        self.getMovesHelper(r,c, self.BISHOP_DIRECTIONS, moves)

    def getQueenMoves(self, r, c, moves):
        """
        Add the queen's moves to moves.
        Params: r, c - queen square; moves - list to add to.
        How: calls getMovesHelper with all 8 directions.
        """
        self.getMovesHelper(r,c, self.ROOK_DIRECTIONS + self.BISHOP_DIRECTIONS, moves)

    def getKingMoves(self, r, c, moves):
        """
        Add the king's legal moves to moves (no castling yet).
        Params: r, c - king square; moves - list to add to.
        How: collects the 8 one-step moves onto empty or enemy squares, plays each one, keeps it only if the king is not in check, then undoes it.
        """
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

    # TODO 1) Should we not add pieceName in the moveID as well ?
    # TODO 2) BUG: when a pawn captures a new piece, undo doesn't get the pawn back
    def __init__(self, start_sq, end_sq, board, enPassantRow=-1, enPassantCol=-1):
        """
        Create a move from one square to another.
        Params: start_sq, end_sq - (row, col) squares; board - current board.
        How: stores the squares, the moved and captured pieces, and a unique moveID built from the four coordinates.
        """
        self.startRow = start_sq[0]
        self.startCol = start_sq[1]
        self.endRow = end_sq[0]
        self.endCol = end_sq[1]
        self.pieceMoved = board[self.startRow][self.startCol]
        # square of the enemy pawn an en passant move captures.
        self.enPassRow = enPassantRow
        self.enPassCol = enPassantCol
        self.pieceCaptured = board[self.enPassRow][self.enPassCol] if self.enPassCol != -1 else board[self.endRow][self.endCol]
        self.moveID = self.startRow * 1000 + self.startCol * 100 + self.endRow * 10 + self.endCol
        

    def __eq__(self, other):
        """
        Compare two moves.
        Params: other - the object to compare with.
        How: two Moves are equal when their moveIDs match.
        """
        if isinstance(other, Move):
            return other.moveID == self.moveID
        return False
    def getChessNotation(self):
        """
        Return the move in simple notation, e.g. 'e2e4'.
        Params: none.
        How: joins the rank-file names of the start and end squares.
        """
        return self.getRankFile(self.startRow, self.startCol) + self.getRankFile(self.endRow, self.endCol)
    
    def getRankFile(self, r, c):
        """
        Convert a square to its chess name, e.g. (6, 4) -> 'e2'.
        Params: r, c - the square.
        How: looks up the file letter for the column and the rank number for the row.
        """
        return self.colsToFiles[c] + self.rowsToRanks[r]




        