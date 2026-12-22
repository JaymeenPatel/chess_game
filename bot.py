"""Simple, easy-to-understand chess bot using python-chess.

Difficulty levels:
- Easy: Random legal moves.
- Medium: Greedy 1-ply evaluation (material + center control).
- Hard: Depth-3 minimax search with alpha-beta pruning.
"""

from __future__ import annotations

import random

import chess

# Standard piece values in centipawns (1 pawn = 100).
PIECE_VALUES: dict[int, int] = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

# Small bonus for controlling central squares (d4, e4, d5, e5) and extended center.
CENTER_SQUARES = {chess.D4, chess.E4, chess.D5, chess.E5}
EXTENDED_CENTER = {
    chess.C3, chess.D3, chess.E3, chess.F3,
    chess.C4, chess.F4,
    chess.C5, chess.F5,
    chess.C6, chess.D6, chess.E6, chess.F6,
}


def evaluate_board(board: chess.Board) -> int:
    """Score the board from White's perspective (positive favors White)."""
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    score = 0
    for sq, piece in board.piece_map().items():
        val = PIECE_VALUES[piece.piece_type]
        if sq in CENTER_SQUARES:
            val += 25
        elif sq in EXTENDED_CENTER:
            val += 10

        if piece.color == chess.WHITE:
            score += val
        else:
            score -= val

    return score


def _ordered_moves(board: chess.Board) -> list[chess.Move]:
    """Order captures and promotions first to speed up alpha-beta pruning."""
    def priority(move: chess.Move) -> int:
        score = 0
        if board.is_capture(move):
            score += 10
        if move.promotion is not None:
            score += 9
        return score

    moves = list(board.legal_moves)
    moves.sort(key=priority, reverse=True)
    return moves


def _minimax(
    board: chess.Board,
    depth: int,
    alpha: int,
    beta: int,
    maximizing: bool,
) -> int:
    """Minimax search with alpha-beta pruning."""
    if depth == 0 or board.is_game_over():
        return evaluate_board(board)

    if maximizing:
        best = -100000
        for move in _ordered_moves(board):
            board.push(move)
            val = _minimax(board, depth - 1, alpha, beta, False)
            board.pop()
            best = max(best, val)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best

    best = 100000
    for move in _ordered_moves(board):
        board.push(move)
        val = _minimax(board, depth - 1, alpha, beta, True)
        board.pop()
        best = min(best, val)
        beta = min(beta, best)
        if beta <= alpha:
            break
    return best


def choose_bot_move(board: chess.Board, difficulty: str = "Medium") -> chess.Move | None:
    """Return a legal move for the side to move based on the chosen difficulty."""
    legal_moves = list(board.legal_moves)
    if not legal_moves:
        return None

    if difficulty == "Easy":
        return random.choice(legal_moves)

    depth = 1 if difficulty == "Medium" else 3
    maximizing = board.turn == chess.WHITE

    best_score = -100000 if maximizing else 100000
    best_moves: list[chess.Move] = []

    for move in _ordered_moves(board):
        board.push(move)
        score = _minimax(board, depth - 1, -100000, 100000, not maximizing)
        board.pop()

        if (maximizing and score > best_score) or (not maximizing and score < best_score):
            best_score = score
            best_moves = [move]
        elif score == best_score:
            best_moves.append(move)

    return random.choice(best_moves)
