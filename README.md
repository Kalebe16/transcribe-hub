## About
TranscribeHub is a minimal audio transcription platform with user authentication.
Each user can upload audio recordings and manage their generated transcripts.
The application provides a simple interface for converting audio into text, backed by a relational database.

## Showcase
![Showcase](https://github.com/Kalebe16/transcribe-hub/blob/main/showcase.png)


## How to run
```bash
cd transcribe-hub

cp -rf ./backend/.env.example ./backend/.env
cp -rf ./frontend/.env.example ./frontend/.env
cp -rf ./db/.env.example ./db/.env

cd docker
docker compose up --build --force-recreate
```
