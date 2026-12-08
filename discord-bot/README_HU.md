# BΛLIN AI Discord bot

## Funkciók
- Slash parancsok: /help, /ping, /kerdes, /elemezes, /kep, /hang
- Megemlítésre válaszoló AI-chat
- Képfeltöltés elemzése
- Szöveg, vers és dalszöveg elemzése
- Magyar TTS hangfájl készítése

## Render beállítás
A Render Blueprint a repository gyökerében lévő render.yaml alapján hoz létre háttérfolyamatot.
A telepítéshez két titkos környezeti változó szükséges:
- DISCORD_TOKEN: a Discord Developer Portal Bot oldalán található bot token
- OPENAI_API_KEY: az OpenAI API kulcs

A titkos értékeket kizárólag a Render Dashboard Environment mezőibe írd be. Ne töltsd fel GitHubra és ne küldd el chatben.

A /hang által készített hang általános magyar gépi hang, nem Darth Vader hangmásolata. A bot jelenleg nem csatlakozik élő hangcsatornához és nem hallgatja a mikrofont.

## Fontos
A Render free worker elérhetősége és 24/7 működése a fiók és a szolgáltatás aktuális csomagfeltételeitől függ; az ingyenes folyamatos futás nem garantálható.
