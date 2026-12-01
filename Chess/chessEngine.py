class GameState:
    def __init__(self):
        # This is 8x8 chess board.
        # the chess pieces are represented by two letters the first represents the color the second the actual piece. "--" represents an empty cell.
        self.board = [
            ["bR", "bK", "bB", "bQ", "bK", "bB", "bK", "bR"],
            ["bp", "bp", "bp", "bp", "bp", "bp", "bp", "bp"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["wp", "wp", "wp", "wp", "wp", "wp", "wp", "wp"],
            ["wR", "wK", "wB", "wQ", "wK", "wB", "wK", "wR"]]
        self.whiteToMove = True
        self.moveLog = []

        