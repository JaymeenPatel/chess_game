"""Streamlit 3D Chess — single-page layout with 3D board on the left and controls on the right."""

from __future__ import annotations

import time

import chess
import chess.pgn
import streamlit as st

from board_component import BOARD_THEMES, render_chess_board
from bot import choose_bot_move

BOARD_WIDGET_KEY = "chess_board"

STARTING_COUNTS: dict[int, int] = {
    chess.QUEEN: 1,
    chess.ROOK: 2,
    chess.BISHOP: 2,
    chess.KNIGHT: 2,
    chess.PAWN: 8,
}
PIECE_VALUES: dict[int, int] = {
    chess.QUEEN: 9,
    chess.ROOK: 5,
    chess.BISHOP: 3,
    chess.KNIGHT: 3,
    chess.PAWN: 1,
}
WHITE_GLYPHS: dict[int, str] = {
    chess.QUEEN: "♕",
    chess.ROOK: "♖",
    chess.BISHOP: "♗",
    chess.KNIGHT: "♘",
    chess.PAWN: "♙",
}
BLACK_GLYPHS: dict[int, str] = {
    chess.QUEEN: "♛",
    chess.ROOK: "♜",
    chess.BISHOP: "♝",
    chess.KNIGHT: "♞",
    chess.PAWN: "♟",
}


# ---------------------------------------------------------------------------
# Session state and game actions
# ---------------------------------------------------------------------------


def init_state() -> None:
    """Initialize session state defaults once per user session."""
    defaults = {
        "board": chess.Board(),
        "mode": "1v1 (Pass & play)",
        "white_name": "Player 1",
        "black_name": "Player 2",
        "human_color": "White",
        "bot_difficulty": "Medium",
        "board_theme": "Royal marble",
        "is_3d": True,
        "board_size": 540,
        "flipped": False,
        "error_msg": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_bot_mode() -> bool:
    """Return True when playing against the bot."""
    return st.session_state.mode == "vs Bot"


def bot_color() -> chess.Color:
    """Return the chess color controlled by the bot."""
    return chess.BLACK if st.session_state.human_color == "White" else chess.WHITE


def bot_turn_pending(board: chess.Board) -> bool:
    """Return True when the bot should think and reply next."""
    return is_bot_mode() and not board.is_game_over() and board.turn == bot_color()


def play_bot_move() -> None:
    """Compute and apply the bot's move."""
    board: chess.Board = st.session_state.board
    if not bot_turn_pending(board):
        return

    move = choose_bot_move(board, st.session_state.bot_difficulty)
    if move is not None:
        board.push(move)


def handle_board_move() -> None:
    """Validate and apply a move emitted by the touchable chessboard."""
    widget_state = st.session_state.get(BOARD_WIDGET_KEY)
    uci = widget_state.get("move") if isinstance(widget_state, dict) else None
    if not uci:
        return

    board: chess.Board = st.session_state.board
    if is_bot_mode() and board.turn == bot_color():
        return

    try:
        move = chess.Move.from_uci(uci)
    except ValueError:
        st.session_state.error_msg = f"Invalid move: {uci}"
        return

    if move in board.legal_moves:
        board.push(move)
        st.session_state.error_msg = ""
    else:
        st.session_state.error_msg = f"Illegal move: {uci}"


def submit_text_move() -> None:
    """Parse and apply an optional move typed in SAN (e.g. Nf3) or UCI (e.g. g1f3)."""
    move_str = st.session_state.move_input.strip()
    st.session_state.move_input = ""
    if not move_str:
        return

    board: chess.Board = st.session_state.board
    if is_bot_mode() and board.turn == bot_color():
        return

    try:
        board.push(board.parse_san(move_str))
        st.session_state.error_msg = ""
        return
    except ValueError:
        pass

    try:
        move = chess.Move.from_uci(move_str)
    except ValueError:
        st.session_state.error_msg = f"Invalid move format: {move_str}"
        return

    if move in board.legal_moves:
        board.push(move)
        st.session_state.error_msg = ""
    else:
        st.session_state.error_msg = f"Illegal move: {move_str}"


def undo_move() -> None:
    """Undo the last move (or last two half-moves in vs Bot mode)."""
    board: chess.Board = st.session_state.board
    if not board.move_stack:
        return

    if is_bot_mode():
        board.pop()
        if board.move_stack and board.turn == bot_color():
            board.pop()
    else:
        board.pop()
    st.session_state.error_msg = ""


def flip_board() -> None:
    """Flip the board orientation."""
    st.session_state.flipped = not st.session_state.flipped


def reset_game() -> None:
    """Restart the current match from the starting position."""
    st.session_state.board = chess.Board()
    st.session_state.error_msg = ""


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------


def get_captured_pieces(board: chess.Board) -> tuple[str, str, int]:
    """Return captured white glyphs, captured black glyphs, and material score."""
    captured_by_white: list[str] = []
    captured_by_black: list[str] = []
    white_score = 0
    black_score = 0

    for piece_type, start_count in STARTING_COUNTS.items():
        white_left = len(board.pieces(piece_type, chess.WHITE))
        black_left = len(board.pieces(piece_type, chess.BLACK))

        captured_black = max(0, start_count - black_left)
        captured_white = max(0, start_count - white_left)

        captured_by_white.extend([BLACK_GLYPHS[piece_type]] * captured_black)
        captured_by_black.extend([WHITE_GLYPHS[piece_type]] * captured_white)

        white_score += white_left * PIECE_VALUES[piece_type]
        black_score += black_left * PIECE_VALUES[piece_type]

    return (
        " ".join(captured_by_white) or "—",
        " ".join(captured_by_black) or "—",
        white_score - black_score,
    )


def format_move_history(board: chess.Board) -> list[str]:
    """Format the game moves into numbered algebraic notation."""
    replay = chess.Board()
    pairs: list[str] = []
    move_num = 1
    current = ""

    for idx, move in enumerate(board.move_stack):
        san = replay.san(move)
        replay.push(move)
        if idx % 2 == 0:
            current = f"{move_num}. {san}"
        else:
            pairs.append(f"{current}  {san}")
            current = ""
            move_num += 1

    if current:
        pairs.append(current)
    return pairs


def export_pgn(board: chess.Board) -> str:
    """Export the current game as standard PGN text."""
    game = chess.pgn.Game.from_board(board)
    game.headers["Event"] = "Streamlit 3D Chess"
    game.headers["White"] = st.session_state.white_name
    game.headers["Black"] = st.session_state.black_name
    return str(game)


def render_status(board: chess.Board) -> None:
    """Display turn status, check alerts, or game-over result with player names."""
    white_name = st.session_state.white_name
    black_name = st.session_state.black_name

    if board.is_checkmate():
        winner = black_name if board.turn == chess.WHITE else white_name
        st.success(f"{winner} wins!", title="Checkmate", icon=":material/emoji_events:")
    elif board.is_stalemate():
        st.warning("Draw by stalemate.", title="Game over", icon=":material/handshake:")
    elif board.is_insufficient_material():
        st.warning(
            "Draw by insufficient material.",
            title="Game over",
            icon=":material/handshake:",
        )
    elif board.is_seventyfive_moves():
        st.warning(
            "Draw by the 75-move rule.",
            title="Game over",
            icon=":material/handshake:",
        )
    elif board.is_fivefold_repetition():
        st.warning(
            "Draw by fivefold repetition.",
            title="Game over",
            icon=":material/handshake:",
        )
    else:
        active_name = white_name if board.turn == chess.WHITE else black_name
        color_label = "White" if board.turn == chess.WHITE else "Black"
        badge_color = "blue" if board.turn == chess.WHITE else "gray"
        if bot_turn_pending(board):
            st.badge(f"{active_name} is thinking...", color="orange")
        else:
            st.badge(f"{active_name} ({color_label}) to move", color=badge_color)
        if board.is_check():
            st.error("King is in check.", icon=":material/warning:")


def apply_ui_theme(theme_name: str) -> None:
    """Apply matching page background and accent styling for the active board theme."""
    cfg = BOARD_THEMES.get(theme_name, BOARD_THEMES["Royal marble"])
    is_dark = st.context.theme.type == "dark"
    bg = cfg["uiBgDark"] if is_dark else cfg["uiBgLight"]
    card = cfg["uiCardDark"] if is_dark else cfg["uiCardLight"]
    accent = cfg["uiAccent"]

    st.html(
        f"""
        <style>
        .stApp {{
            background-color: {bg};
            transition: background-color 220ms ease;
        }}
        .st-key-new_game_btn button {{
            background-color: {accent} !important;
            border-color: {accent} !important;
            color: #ffffff !important;
        }}
        .st-key-status_card {{
            background-color: {card};
            border-radius: 12px;
        }}
        </style>
        """
    )


# ---------------------------------------------------------------------------
# Single-page App Layout (Board Left, All Info & Controls Right)
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="3D Python chess",
    page_icon="♟️",
    layout="wide",
)

init_state()
board: chess.Board = st.session_state.board
active_theme = st.session_state.board_theme or "Royal marble"
apply_ui_theme(active_theme)

with st.sidebar:
    st.subheader("Display settings", anchor=False)
    board_size = st.slider(
        "Board size (px)",
        min_value=380,
        max_value=820,
        step=20,
        key="board_size",
    )
    st.caption("Adjust the slider so the board fits your screen.")

board_col, panel_col = st.columns([2.05, 1], gap="large", vertical_alignment="top")

with panel_col:
    st.title("3D Python chess", anchor=False)

    with st.expander("Players & mode", icon=":material/group:", expanded=True):
        mode = (
            st.segmented_control(
                "Game mode",
                options=["1v1 (Pass & play)", "vs Bot"],
                key="mode",
            )
            or "1v1 (Pass & play)"
        )

        if mode == "1v1 (Pass & play)":
            col_w, col_b = st.columns(2)
            with col_w:
                white_input = st.text_input(
                    "White player",
                    value=st.session_state.white_name,
                    max_chars=24,
                    placeholder="Player 1",
                )
            with col_b:
                black_default = (
                    "Player 2"
                    if st.session_state.black_name.startswith("Bot")
                    else st.session_state.black_name
                )
                black_input = st.text_input(
                    "Black player",
                    value=black_default,
                    max_chars=24,
                    placeholder="Player 2",
                )
            st.session_state.white_name = white_input.strip() or "Player 1"
            st.session_state.black_name = black_input.strip() or "Player 2"
        else:
            col_name, col_side = st.columns([1.2, 1])
            with col_name:
                player_input = st.text_input(
                    "Your name",
                    value=(
                        st.session_state.black_name
                        if st.session_state.human_color == "Black"
                        and not st.session_state.black_name.startswith("Bot")
                        else (
                            "Player 1"
                            if st.session_state.white_name.startswith("Bot")
                            else st.session_state.white_name
                        )
                    ),
                    max_chars=24,
                    placeholder="Player 1",
                )
            with col_side:
                human_color = (
                    st.segmented_control(
                        "Play as",
                        options=["White", "Black"],
                        key="human_color",
                    )
                    or "White"
                )

            difficulty = (
                st.segmented_control(
                    "Bot difficulty",
                    options=["Easy", "Medium", "Hard"],
                    key="bot_difficulty",
                )
                or "Medium"
            )
            bot_label = f"Bot ({difficulty})"
            clean_player = player_input.strip() or "Player 1"
            if human_color == "White":
                st.session_state.white_name = clean_player
                st.session_state.black_name = bot_label
            else:
                st.session_state.white_name = bot_label
                st.session_state.black_name = clean_player

    waiting_for_bot = bot_turn_pending(board)

    with st.container(border=True, key="status_card"):
        render_status(board)

        white_captures, black_captures, advantage = get_captured_pieces(board)
        white_adv = f" (+{advantage})" if advantage > 0 else ""
        black_adv = f" (+{-advantage})" if advantage < 0 else ""

        cap_w, cap_b = st.columns(2)
        with cap_w:
            st.markdown(f"**♔ {st.session_state.white_name}{white_adv}**")
            st.caption(white_captures)
        with cap_b:
            st.markdown(f"**♚ {st.session_state.black_name}{black_adv}**")
            st.caption(black_captures)

        can_undo = len(board.move_stack) > (
            1 if is_bot_mode() and st.session_state.human_color == "Black" else 0
        )
        btn_undo, btn_flip, btn_new = st.columns(3)
        with btn_undo:
            st.button(
                "Undo",
                icon=":material/undo:",
                on_click=undo_move,
                disabled=not can_undo,
                width="stretch",
            )
        with btn_flip:
            st.button(
                "Flip",
                icon=":material/swap_vert:",
                on_click=flip_board,
                width="stretch",
            )
        with btn_new:
            st.button(
                "New",
                key="new_game_btn",
                icon=":material/refresh:",
                on_click=reset_game,
                type="primary",
                width="stretch",
            )

    is_3d = st.toggle("3D perspective board", key="is_3d")
    theme = (
        st.segmented_control(
            "Board theme",
            options=list(BOARD_THEMES.keys()),
            key="board_theme",
        )
        or "Royal marble"
    )

    with st.expander("Move history", icon=":material/history:", expanded=False):
        moves = format_move_history(board)
        if moves:
            with st.container(height=150, border=False):
                st.code("\n".join(moves), language=None)
            st.download_button(
                "Download PGN",
                data=export_pgn(board),
                file_name="chess_game.pgn",
                mime="application/x-chess-pgn",
                icon=":material/download:",
                width="stretch",
            )
        else:
            st.caption("No moves played yet.")

with board_col:
    render_chess_board(
        board,
        flipped=st.session_state.flipped,
        theme=theme,
        is_3d=is_3d,
        board_size=board_size,
        key=BOARD_WIDGET_KEY,
        on_move_change=handle_board_move,
    )

    if st.session_state.error_msg:
        st.error(st.session_state.error_msg, icon=":material/error:")

    if not board.is_game_over() and not waiting_for_bot:
        with st.expander("Type a move (SAN or UCI)", icon=":material/keyboard:"):
            st.text_input(
                "Enter move",
                key="move_input",
                on_change=submit_text_move,
                placeholder="e.g. e4, Nf3, or e2e4",
                label_visibility="collapsed",
            )

# Pause briefly so the player sees their own move slide before the bot replies.
if waiting_for_bot:
    time.sleep(0.65)
    play_bot_move()
    st.rerun()
