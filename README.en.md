# family-hub-dinner-button

[Versión en español](README.md)

A page with three buttons for the Samsung Family Hub fridge. Each one makes
every Google Home in the house announce a message, through Home Assistant.

## Install

1. `cp .env.example .env && chmod 600 .env` and fill in `HA_TOKEN`, `TTS_ENTITY` and `SPEAKER_ENTITY`.
2. `docker compose up -d --build`
3. Open `http://SERVER-IP:8090`.

## Update

```bash
git pull && docker compose up -d --build button
```

`.env` (the token) and `homeassistant/` (the Home Assistant configuration) are not
committed to Git. Don't expose ports 8090 or 8123 to the internet.
