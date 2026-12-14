<p align="center"><img src="static/pip.webp" width="94" alt="Pip, a smiling peach"></p>
<h1 align="center">Pipkin</h1>
<p align="center">A self-hosted baby name app for two. Vote separately, discover your matches and find a favorite together.</p>

<p align="center">
<a href="LICENSE"><img alt="AGPL v3" src="https://img.shields.io/badge/license-AGPLv3-512f46"></a>
<a href="https://github.com/jbarnell1/pipkin/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/jbarnell1/pipkin/actions/workflows/test.yml/badge.svg"></a>
</p>

![Pipkin's discovery deck showing Luna in a meadow](docs/desktop.webp)

The first person to say a name out loud can end up steering the whole conversation. Pipkin gives each of you a private place to think, then shows you where you agree.

- **Start with your family.** Pick a few names and styles, rule out names in use, and suggest people you’d like to honor. Each person can change their answers at any time.
- **Take a few cards at a time.** Swipe left to pass, up for maybe or right to love. Use the buttons or arrow keys instead if you prefer. Undo a vote or revisit it in My list.
- **See what works in real life.** Check initials, try out everyday sentences, hear the full name with an installed English voice and explore US popularity over time.
- **Make a shortlist.** Two hearts make a match. The shared maybe list holds names that both of you are willing to consider.
- **Choose between pairs.** Pick one of two names at a time or order your matches by hand. Both rankings stay hidden until you save the same set. The lowest sum of positions wins and ties share a place.

<p align="center">
<img src="docs/mobile.webp" width="30%" alt="Phone voting screen">
<img src="docs/details.webp" width="30%" alt="Testing the sound of a name">
<img src="docs/rank.webp" width="30%" alt="Joint rankings">
</p>

## Try the demo

On a Linux host with Git and Docker Compose, run the following in a new checkout.

```sh
git clone https://github.com/jbarnell1/pipkin.git
cd pipkin
cp .env.example .env
sudo install -d -m 700 -o 10001 -g 10001 data
docker compose up -d --build
```

Open [localhost on port 8380](http://127.0.0.1:8380) and choose Alex or Sam. Use separate browser profiles to try both, or switch in the account menu. **Keep demo mode on localhost.** Anyone who can reach it can switch profiles. Demo data lives in a separate database.

## Set up your household

1. Pick an HTTPS origin for Pipkin, such as `https://names.example.org`. Proxy it to `http://127.0.0.1:8380` on the same host. Serve at the domain root and preserve the browser’s Origin header.
2. In [Pocket ID](https://pocket-id.org/docs/setup/connect-an-app), create a confidential client. Enable PKCE and set the callback to `https://names.example.org/callback` with your actual origin. The server must be able to reach Pocket ID over HTTPS.
3. Edit `.env`. Set `PIPKIN_DEMO=0`, `BASE_URL` to the public origin and `OIDC_ISSUER` to the Pocket ID issuer. Add the client ID and secret. Set `OIDC_SUBJECTS` to the two Pocket ID user UUIDs separated by one comma without spaces. Use the IDs that appear in the OIDC sub claim. Generate a random signing secret with `openssl rand -hex 48` and put it in `PIPKIN_SECRET`.
4. Restrict access to the file with `chmod 600 .env`. Run `docker compose up -d --build` and check `docker compose ps`. Each person signs in on their own device.

The app serves one household per installation. SQLite stores the questionnaires, votes, undo history and rankings in `data/pipkin.sqlite`. To back up, stop the container, copy the data directory and protected settings to private storage, then start it again. Restore them with the same ownership. To upgrade, pull changes and rebuild with Compose. The health endpoint is `/healthz`.

## Where the names come from

The bundled catalog contains 52,123 spellings from [US Social Security national data](https://www.ssa.gov/OACT/babynames/limits.html), 1880 through 2025. You can search and add names outside that collection. Recommendations run on the server, with no AI account or outbound name queries. Fonts, artwork and icons are bundled.

The two decks influence each other. A partner’s positive choices can surface as suggestions. The app never labels those votes before you vote, but a distinctive custom spelling might give you a hint. See [data and design notes](docs/data.md) for coverage and ranking details.

## Development

Python 3.12, Flask, Authlib, SQLite and a browser client written in JavaScript and CSS. No frontend build step.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests
PIPKIN_DEMO=1 python app.py
```

[Contributing](CONTRIBUTING.md) · [Private reports](SECURITY.md) · [AGPL v3](LICENSE) · [Artwork prompts](docs/artwork.md)
