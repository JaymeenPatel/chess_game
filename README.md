# 3D Python Chess (Streamlit)

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://jaymeenpatel-chess-game-main-pjvpvb.streamlit.app/)

**Live demo:** https://jaymeenpatel-chess-game-main-pjvpvb.streamlit.app/

A clean, touch-friendly 3D chess web app built with **Python**, **Streamlit**, and **`python-chess`**. Includes **1v1 pass & play** and **vs Bot** mode, working smoothly on both touch screens and desktop browsers.

## Features

- **3D landing page & board**: Interactive 3D hero showcase and a toggleable **3D perspective board** with depth frame and elevated pieces.
- **1v1 & vs Bot modes**: Enter custom player names for 1v1 pass & play, or play as White/Black against the built-in bot (**Easy**, **Medium**, **Hard**).
- **Touch & mouse play**: Tap-to-move and smooth drag-and-drop powered by unified pointer events.
- **Visual move guides**: Legal move dots, capture rings, last-move highlight, and a pulsing check alert.
- **Pawn promotion picker**: Clean in-board dialog to choose Queen, Rook, Bishop, or Knight.
- **Board themes**: Switch between **Classic wood**, **Emerald**, and **Ocean slate**.
- **Game controls**: Undo move, Flip board, New game, Lobby navigation, and optional keyboard move input (SAN or UCI).
- **Captured pieces & history**: Live material advantage tracker, numbered algebraic move list, and **Download PGN** export.
- **Full chess rules**: Check, checkmate, stalemate, insufficient material, 75-move rule, and fivefold repetition handled by `python-chess`.
- **Light & dark mode**: Dual theme configured in `.streamlit/config.toml`.

## Quick start

1. **Clone the repository**

   ```bash
   git clone https://github.com/<your-username>/chess_game.git
   cd chess_game
   ```

2. **Create a virtual environment and install dependencies**

   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Run the app**

   ```bash
   streamlit run main.py
   ```

   Open the local URL shown in your terminal (usually `http://localhost:8501`).

## Project structure

```text
chess_game/
├── .streamlit/
│   └── config.toml        # Dual light/dark theme settings
├── board_component.py     # Interactive 3D hero & touch chessboard (CCv2)
├── bot.py                 # Chess bot (Easy, Medium, Hard with alpha-beta)
├── main.py                # Landing page, game state, controls, and layout
├── requirements.txt       # Python dependencies
├── .gitignore             # Excludes venv, caches, and local tooling
└── README.md
```

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app**, select your repository, branch `main`, and main file `main.py`.
4. Click **Deploy** to share your playable chess link.

## Built with

- [Streamlit](https://streamlit.io/) — UI framework & Custom Components v2
- [python-chess](https://python-chess.readthedocs.io/) — chess rules, move validation, PGN export, and vector piece SVGs
