"""3D Python Chess — modern Chess.com/Lichess-inspired UI with 3D board, clocks, hints, and bot."""

from __future__ import annotations

import time

import chess
import chess.pgn
import streamlit as st

from board_component import BOARD_THEMES, render_chess_board
from bot import choose_bot_move, evaluate_board

BOARD_WIDGET_KEY = "chess_board"

TIME_CONTROLS: dict[str, int | None] = {
    "Untimed": None,
    "3 min": 180,
    "5 min": 300,
    "10 min": 600,
}

# Common opening prefixes (UCI move sequences -> opening name).
OPENINGS: list[tuple[tuple[str, ...], str]] = [
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"), "Ruy Lopez"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"), "Italian Game"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "d2d4"), "Scotch Game"),
    (("e2e4", "e7e5", "f2f4"), "King's Gambit"),
    (("e2e4", "c7c5"), "Sicilian Defense"),
    (("e2e4", "e7e6"), "French Defense"),
    (("e2e4", "c7c6"), "Caro-Kann Defense"),
    (("e2e4", "d7d5"), "Scandinavian Defense"),
    (("d2d4", "d7d5", "c2c4", "e7e6"), "Queen's Gambit Declined"),
    (("d2d4", "d7d5", "c2c4", "c7c6"), "Slav Defense"),
    (("d2d4", "d7d5", "c2c4"), "Queen's Gambit"),
    (("d2d4", "g8f6", "c2c4", "g7g6"), "King's Indian Defense"),
    (("d2d4", "g8f6", "c1f4"), "London System"),
    (("c2c4",), "English Opening"),
    (("g1f3",), "Réti Opening"),
    (("e2e4", "e7e5"), "King's Pawn Game"),
    (("e2e4",), "King's Pawn Opening"),
    (("d2d4",), "Queen's Pawn Opening"),
]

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
# Session state, clocks, and game actions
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
        "board_theme": "Studio wood",
        "is_3d": True,
        "sound_enabled": True,
        "board_size": 540,
        "flipped": False,
        "time_control": "Untimed",
        "white_time": 300.0,
        "black_time": 300.0,
        "last_tick": time.monotonic(),
        "hint_move": None,
        "error_msg": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_bot_mode() -> bool:
    return st.session_state.mode == "vs Bot"


def bot_color() -> chess.Color:
    return chess.BLACK if st.session_state.human_color == "White" else chess.WHITE


def bot_turn_pending(board: chess.Board) -> bool:
    return (
        is_bot_mode()
        and not board.is_game_over()
        and not is_timed_out()
        and board.turn == bot_color()
    )


def update_clock() -> None:
    """Deduct elapsed time from the active player's clock when timed."""
    now = time.monotonic()
    elapsed = max(0.0, now - st.session_state.last_tick)
    st.session_state.last_tick = now

    board: chess.Board = st.session_state.board
    if TIME_CONTROLS.get(st.session_state.time_control) is None:
        return
    if not board.move_stack or board.is_game_over() or is_timed_out():
        return

    if board.turn == chess.WHITE:
        st.session_state.white_time = max(0.0, st.session_state.white_time - elapsed)
    else:
        st.session_state.black_time = max(0.0, st.session_state.black_time - elapsed)


def is_timed_out() -> bool:
    if TIME_CONTROLS.get(st.session_state.time_control) is None:
        return False
    return st.session_state.white_time <= 0 or st.session_state.black_time <= 0


def reset_clocks() -> None:
    seconds = TIME_CONTROLS.get(st.session_state.time_control) or 300
    st.session_state.white_time = float(seconds)
    st.session_state.black_time = float(seconds)
    st.session_state.last_tick = time.monotonic()


def play_bot_move() -> None:
    board: chess.Board = st.session_state.board
    if not bot_turn_pending(board):
        return
    move = choose_bot_move(board, st.session_state.bot_difficulty)
    if move is not None:
        board.push(move)
        st.session_state.hint_move = None
        st.session_state.last_tick = time.monotonic()


def handle_board_move() -> None:
    widget_state = st.session_state.get(BOARD_WIDGET_KEY)
    uci = widget_state.get("move") if isinstance(widget_state, dict) else None
    if not uci:
        return

    update_clock()
    board: chess.Board = st.session_state.board
    if is_timed_out() or (is_bot_mode() and board.turn == bot_color()):
        return

    try:
        move = chess.Move.from_uci(uci)
    except ValueError:
        st.session_state.error_msg = f"Invalid move: {uci}"
        return

    if move in board.legal_moves:
        board.push(move)
        st.session_state.hint_move = None
        st.session_state.error_msg = ""
        st.session_state.last_tick = time.monotonic()
    else:
        st.session_state.error_msg = f"Illegal move: {uci}"


def submit_text_move() -> None:
    move_str = st.session_state.move_input.strip()
    st.session_state.move_input = ""
    if not move_str:
        return

    update_clock()
    board: chess.Board = st.session_state.board
    if is_timed_out() or (is_bot_mode() and board.turn == bot_color()):
        return

    try:
        board.push(board.parse_san(move_str))
        st.session_state.hint_move = None
        st.session_state.error_msg = ""
        st.session_state.last_tick = time.monotonic()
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
        st.session_state.hint_move = None
        st.session_state.error_msg = ""
        st.session_state.last_tick = time.monotonic()
    else:
        st.session_state.error_msg = f"Illegal move: {move_str}"


def show_hint() -> None:
    """Highlight a recommended move on the board."""
    board: chess.Board = st.session_state.board
    if board.is_game_over() or is_timed_out():
        return
    move = choose_bot_move(board, "Hard")
    if move is not None:
        st.session_state.hint_move = {
            "from": chess.square_name(move.from_square),
            "to": chess.square_name(move.to_square),
        }


def undo_move() -> None:
    board: chess.Board = st.session_state.board
    if not board.move_stack:
        return
    if is_bot_mode():
        board.pop()
        if board.move_stack and board.turn == bot_color():
            board.pop()
    else:
        board.pop()
    st.session_state.hint_move = None
    st.session_state.error_msg = ""
    st.session_state.last_tick = time.monotonic()


def flip_board() -> None:
    st.session_state.flipped = not st.session_state.flipped


def reset_game() -> None:
    st.session_state.board = chess.Board()
    st.session_state.hint_move = None
    st.session_state.error_msg = ""
    reset_clocks()


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------


def detect_opening(board: chess.Board) -> str:
    """Identify the current opening name from played moves."""
    if not board.move_stack:
        return "Starting position"
    uci_seq = tuple(m.uci() for m in board.move_stack[:6])
    for prefix, name in OPENINGS:
        if len(uci_seq) >= len(prefix) and uci_seq[: len(prefix)] == prefix:
            return name
    return "Custom position"


def format_clock(seconds: float) -> str:
    secs = max(0, int(seconds))
    return f"{secs // 60:02d}:{secs % 60:02d}"


def get_captured_pieces(board: chess.Board) -> tuple[str, str, int]:
    captured_by_white: list[str] = []
    captured_by_black: list[str] = []
    white_score = 0
    black_score = 0

    for piece_type, start_count in STARTING_COUNTS.items():
        white_left = len(board.pieces(piece_type, chess.WHITE))
        black_left = len(board.pieces(piece_type, chess.BLACK))

        captured_by_white.extend(
            [BLACK_GLYPHS[piece_type]] * max(0, start_count - black_left)
        )
        captured_by_black.extend(
            [WHITE_GLYPHS[piece_type]] * max(0, start_count - white_left)
        )
        white_score += white_left * PIECE_VALUES[piece_type]
        black_score += black_left * PIECE_VALUES[piece_type]

    return (
        " ".join(captured_by_white) or "—",
        " ".join(captured_by_black) or "—",
        white_score - black_score,
    )


def format_move_history(board: chess.Board) -> list[str]:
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
    game = chess.pgn.Game.from_board(board)
    game.headers["Event"] = "3D Python Chess"
    game.headers["White"] = st.session_state.white_name
    game.headers["Black"] = st.session_state.black_name
    return str(game)


def apply_ui_theme(theme_name: str) -> None:
    cfg = BOARD_THEMES.get(theme_name, BOARD_THEMES["Studio wood"])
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


def render_player_bar(
    *,
    name: str,
    is_white: bool,
    captures: str,
    advantage: int,
    is_active: bool,
    clock_text: str,
) -> None:
    """Render a sleek Chess.com-style player strip above or below the board."""
    glyph = "♔" if is_white else "♚"
    adv_text = f"  (+{advantage})" if advantage > 0 else ""
    dot = "● " if is_active else ""
    with st.container(border=True):
        c_name, c_cap, c_clk = st.columns([2, 2, 1], vertical_alignment="center")
        with c_name:
            st.markdown(f"**{dot}{glyph} {name}**{adv_text}")
        with c_cap:
            st.caption(captures)
        with c_clk:
            st.markdown(f"`{clock_text}`", text_alignment="right")


@st.fragment(run_every=1)
def render_live_clock_strip() -> None:
    """Tick the active clock every second without re-rendering the 3D board."""
    update_clock()
    if TIME_CONTROLS.get(st.session_state.time_control) is None:
        return
    w_str = format_clock(st.session_state.white_time)
    b_str = format_clock(st.session_state.black_time)
    st.caption(f"⏱ Clocks — White: **{w_str}** · Black: **{b_str}**")


def render_status(board: chess.Board) -> None:
    white_name = st.session_state.white_name
    black_name = st.session_state.black_name

    if is_timed_out():
        winner = black_name if st.session_state.white_time <= 0 else white_name
        st.success(f"{winner} wins on time!", title="Time out", icon=":material/timer:")
    elif board.is_checkmate():
        winner = black_name if board.turn == chess.WHITE else white_name
        st.success(f"{winner} wins!", title="Checkmate", icon=":material/emoji_events:")
    elif board.is_stalemate():
        st.warning("Draw by stalemate.", title="Game over", icon=":material/handshake:")
    elif board.is_insufficient_material():
        st.warning("Draw by insufficient material.", title="Game over", icon=":material/handshake:")
    elif board.is_seventyfive_moves():
        st.warning("Draw by the 75-move rule.", title="Game over", icon=":material/handshake:")
    elif board.is_fivefold_repetition():
        st.warning("Draw by fivefold repetition.", title="Game over", icon=":material/handshake:")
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


# ---------------------------------------------------------------------------
# App Layout
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="3D Python chess",
    page_icon="♟️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_state()
update_clock()
board: chess.Board = st.session_state.board
active_theme = st.session_state.board_theme or "Studio wood"
apply_ui_theme(active_theme)
waiting_for_bot = bot_turn_pending(board)

# Slim top header
hdr_left, hdr_right = st.columns([2.5, 1], vertical_alignment="center")
with hdr_left:
    st.title("3D Python chess", anchor=False)
with hdr_right:
    st.badge(detect_opening(board), icon=":material/menu_book:", color="gray")

board_col, panel_col = st.columns([2.05, 1], gap="large", vertical_alignment="top")

with panel_col:
    with st.container(border=True, key="status_card"):
        render_status(board)

        can_undo = len(board.move_stack) > (
            1 if is_bot_mode() and st.session_state.human_color == "Black" else 0
        )
        b_undo, b_flip, b_hint, b_new = st.columns(4)
        with b_undo:
            st.button(
                "Undo",
                icon=":material/undo:",
                on_click=undo_move,
                disabled=not can_undo,
                width="stretch",
            )
        with b_flip:
            st.button(
                "Flip",
                icon=":material/swap_vert:",
                on_click=flip_board,
                width="stretch",
            )
        with b_hint:
            st.button(
                "Hint",
                icon=":material/lightbulb:",
                on_click=show_hint,
                disabled=board.is_game_over() or is_timed_out() or waiting_for_bot,
                width="stretch",
            )
        with b_new:
            st.button(
                "New",
                key="new_game_btn",
                icon=":material/refresh:",
                on_click=reset_game,
                type="primary",
                width="stretch",
            )

    tab_match, tab_moves, tab_design = st.tabs(
        ["Match", "Moves", "Design"]
    )

    with tab_match:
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

        st.segmented_control(
            "Time control",
            options=list(TIME_CONTROLS.keys()),
            key="time_control",
            on_change=reset_clocks,
        )

        if not board.is_game_over() and not is_timed_out() and not waiting_for_bot:
            st.text_input(
                "Type a move (SAN or UCI)",
                key="move_input",
                on_change=submit_text_move,
                placeholder="e.g. e4, Nf3, or e2e4",
            )

    with tab_moves:
        cp = evaluate_board(board)
        # Convert centipawn score to a 0..1 bar (clamped at +/- 8 pawns).
        clamped = max(-800, min(800, cp))
        white_share = (clamped + 800) / 1600
        eval_text = "Equal (0.0)" if cp == 0 else f"{'+' if cp > 0 else ''}{cp / 100:.1f}"
        st.progress(white_share, text=f"Evaluation: {eval_text}")

        moves = format_move_history(board)
        if moves:
            with st.container(height=180, border=False):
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

        st.caption("Position FEN")
        st.code(board.fen(), language=None)

    with tab_design:
        theme = (
            st.segmented_control(
                "Board theme",
                options=list(BOARD_THEMES.keys()),
                key="board_theme",
            )
            or "Studio wood"
        )
        is_3d = st.toggle("3D perspective board", key="is_3d")
        sound_enabled = st.toggle("Move sound effects", key="sound_enabled")
        board_size = st.slider(
            "Board size (px)",
            min_value=380,
            max_value=820,
            step=20,
            key="board_size",
        )

with board_col:
    if TIME_CONTROLS.get(st.session_state.time_control) is not None:
        render_live_clock_strip()

    white_captures, black_captures, advantage = get_captured_pieces(board)
    w_clock = (
        "∞"
        if TIME_CONTROLS.get(st.session_state.time_control) is None
        else format_clock(st.session_state.white_time)
    )
    b_clock = (
        "∞"
        if TIME_CONTROLS.get(st.session_state.time_control) is None
        else format_clock(st.session_state.black_time)
    )
    game_active = not board.is_game_over() and not is_timed_out()

    top_is_white = st.session_state.flipped
    if top_is_white:
        render_player_bar(
            name=st.session_state.white_name,
            is_white=True,
            captures=white_captures,
            advantage=max(0, advantage),
            is_active=game_active and board.turn == chess.WHITE,
            clock_text=w_clock,
        )
    else:
        render_player_bar(
            name=st.session_state.black_name,
            is_white=False,
            captures=black_captures,
            advantage=max(0, -advantage),
            is_active=game_active and board.turn == chess.BLACK,
            clock_text=b_clock,
        )

    render_chess_board(
        board,
        flipped=st.session_state.flipped,
        theme=theme,
        is_3d=is_3d,
        board_size=board_size,
        hint_move=st.session_state.hint_move,
        sound_enabled=sound_enabled,
        key=BOARD_WIDGET_KEY,
        on_move_change=handle_board_move,
    )

    if top_is_white:
        render_player_bar(
            name=st.session_state.black_name,
            is_white=False,
            captures=black_captures,
            advantage=max(0, -advantage),
            is_active=game_active and board.turn == chess.BLACK,
            clock_text=b_clock,
        )
    else:
        render_player_bar(
            name=st.session_state.white_name,
            is_white=True,
            captures=white_captures,
            advantage=max(0, advantage),
            is_active=game_active and board.turn == chess.WHITE,
            clock_text=w_clock,
        )

    if st.session_state.error_msg:
        st.error(st.session_state.error_msg, icon=":material/error:")

# Pause briefly so the player sees their own move slide before the bot replies.
if waiting_for_bot:
    time.sleep(0.65)
    play_bot_move()
    st.rerun()
