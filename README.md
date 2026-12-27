# family-hub-dinner-button

[English version](README.en.md)

Página con tres botones para el refrigerador Samsung Family Hub. Cada uno hace
que todos los Google Home de la casa anuncien un mensaje, a través de Home Assistant.

## Instalar

1. `cp .env.example .env && chmod 600 .env` y completa `HA_TOKEN`, `TTS_ENTITY` y `SPEAKER_ENTITY`.
2. `docker compose up -d --build`
3. Abre `http://IP-DEL-SERVIDOR:8090`.

## Actualizar

```bash
git pull && docker compose up -d --build button
```

`.env` (el token) y `homeassistant/` (la configuración de Home Assistant) no se
suben a Git. No expongas los puertos 8090 ni 8123 a internet.
