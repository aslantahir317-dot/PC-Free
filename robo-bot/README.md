# ROBO BOT inside PC-Free

This folder runs the ROBO BOT prototype inside the Windows desktop session provided by PC-Free. It uses ordinary visible keyboard and mouse input through PyAutoGUI.

## Start
1. Start the PC-Free Windows desktop in Codespaces and open its noVNC desktop.
2. Install Python 3.11+ inside that Windows desktop.
3. Open this `robo-bot` folder in Windows and double-click `start.bat`.
4. Enter a private API key when prompted. Keep it secret.
5. The local API listens on `http://127.0.0.1:8765`; open `/docs` in the same Windows desktop browser and authorize with the `X-API-Key` header.

## Demonstration and run
- `POST /demo/start`, then send keyboard examples through `POST /action`.
- `POST /demo/stop` ends recording.
- `POST /agent/run` starts a bounded run (maximum 100 actions).
- `POST /agent/stop` requests a stop.
- `GET /agent/status` reports state.

## Limitations
This is an experimental visual imitation prototype. It matches tiny 8x8 grayscale screen hashes to previously recorded keyboard actions. It does not understand game goals or scenes, and it has not been validated in Roblox. It records only keyboard actions sent through its API, not physical key presses or mouse movement. A cloud Windows desktop must already be running; adding these files does not start a Codespace or guarantee free compute time. Never provide Roblox passwords, browser cookies, or session tokens to the bot. Follow the game's rules.
