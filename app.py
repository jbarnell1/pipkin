"""Pipkin is a single-household app for exactly two independent voters."""

import json
import os
import secrets
import sqlite3
import unicodedata
from contextlib import closing
from datetime import timedelta
from pathlib import Path

from authlib.common.errors import AuthlibBaseError
from authlib.integrations.flask_client import OAuth
from flask import Flask, abort, jsonify, redirect, render_template, request, session
from joserfc.errors import JoseError
from requests import RequestException

import catalog

SCHEMA = """
CREATE TABLE IF NOT EXISTS people (
    id TEXT PRIMARY KEY, display TEXT NOT NULL, profile TEXT NOT NULL DEFAULT '{}',
    ranking TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS votes (
    person TEXT NOT NULL, name TEXT NOT NULL, vote TEXT NOT NULL,
    PRIMARY KEY (person, name)
);
CREATE TABLE IF NOT EXISTS changes (
    id INTEGER PRIMARY KEY, person TEXT NOT NULL, name TEXT NOT NULL, previous TEXT
);
"""
FILTERS = {
    "gender": ["Girl", "Boy", "Unisex"],
    "size": ["Short", "Medium", "Long"],
    "pop": ["Top 100", "Familiar", "Rare"],
}
STYLES = set(catalog.STYLES) | {"Timeless", "Short", "Modern", "Rare"}


def clean_name(value):
    if not isinstance(value, str):
        abort(400)
    value = " ".join(unicodedata.normalize("NFC", value).split())
    if (
        not 1 <= len(value) <= 35
        or not value[0].isalpha()
        or not all(
            c.isalpha() or c in " -'’" or unicodedata.category(c).startswith("M")
            for c in value
        )
    ):
        abort(400)
    return value.title()


def clean_profile(data):
    if not isinstance(data, dict):
        abort(400)
    out = {}
    for field in ("likes", "avoid", "family", "honor"):
        text = data.get(field, "")
        if not isinstance(text, str) or len(text) > 500:
            abort(400)
        names = list(dict.fromkeys(clean_name(n) for n in catalog.split_names(text)))
        if len(names) > 24:
            abort(400)
        out[field] = ", ".join(names)
    for field in ("surname", "middle"):
        value = data.get(field, "")
        out[field] = clean_name(value) if value else ""
    styles = data.get("styles", [])
    if not isinstance(styles, list) or any(
        not isinstance(s, str) or s not in STYLES for s in styles
    ):
        abort(400)
    out["styles"] = list(dict.fromkeys(styles))
    return out


def ballot(db, person):
    return dict(
        db.execute(
            "SELECT name,vote FROM votes WHERE person=? ORDER BY rowid DESC", (person,)
        )
    )


def ordered(saved, mutual):
    existing = [n for n in saved if n in mutual]
    return existing + sorted(mutual.difference(existing))


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATA_DIR=os.getenv("DATA_DIR", "data"),
        DEMO=os.getenv("PIPKIN_DEMO") == "1",
        BASE_URL=os.getenv("BASE_URL", "").rstrip("/"),
        ISSUER=os.getenv("OIDC_ISSUER", "").rstrip("/"),
        CLIENT_ID=os.getenv("OIDC_CLIENT_ID"),
        CLIENT_SECRET=os.getenv("OIDC_CLIENT_SECRET"),
        PEOPLE=os.getenv("OIDC_SUBJECTS", "").split(","),
        SECRET_KEY=os.getenv("PIPKIN_SECRET"),
        MAX_CONTENT_LENGTH=32768,
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_NAME="__Host-pipkin",
        SESSION_COOKIE_SECURE=True,
    )
    if config:
        app.config.update(config)
    cfg = app.config
    demo = cfg["DEMO"]
    if demo:
        cfg.update(
            PEOPLE=["alex", "sam"],
            SECRET_KEY=secrets.token_hex(32),
            SESSION_COOKIE_SECURE=False,
            SESSION_COOKIE_NAME="pipkin_demo",
        )
    else:
        if (
            not all(cfg.get(k) for k in ("CLIENT_ID", "CLIENT_SECRET", "SECRET_KEY"))
            or not all(cfg[k].startswith("https://") for k in ("BASE_URL", "ISSUER"))
            or len(cfg["PEOPLE"]) != 2
            or len(set(cfg["PEOPLE"])) != 2
            or not all(cfg["PEOPLE"])
        ):
            raise RuntimeError(
                "Set HTTPS URLs, secrets and two different OIDC subject IDs. See .env.example."
            )
        oidc = OAuth(app).register(
            "pocket",
            client_id=cfg["CLIENT_ID"],
            client_secret=cfg["CLIENT_SECRET"],
            server_metadata_url=cfg["ISSUER"] + "/.well-known/openid-configuration",
            client_kwargs={"scope": "openid profile", "code_challenge_method": "S256"},
        )
    directory = Path(cfg["DATA_DIR"])
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ("demo.sqlite" if demo else "pipkin.sqlite")

    def connect():
        return sqlite3.connect(path, timeout=8)

    with closing(connect()) as db, db:
        db.executescript(SCHEMA)
        for i, person in enumerate(cfg["PEOPLE"]):
            label = person.title() if demo else f"Partner {i + 1}"
            db.execute(
                "INSERT OR IGNORE INTO people(id,display) VALUES(?,?)", (person, label)
            )

    @app.after_request
    def headers(response):
        response.headers.update(
            {
                "Cache-Control": "no-store"
                if request.endpoint != "static"
                else "public,max-age=3600",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; "
                "frame-ancestors 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'",
            }
        )
        return response

    @app.before_request
    def protect():
        if request.method == "POST":
            expected = request.host_url.rstrip("/") if demo else cfg["BASE_URL"]
            if request.headers.get("Origin") != expected or not request.is_json:
                abort(403)
        if (
            request.path.startswith("/api/")
            and session.get("user") not in cfg["PEOPLE"]
        ):
            abort(401)

    @app.get("/healthz")
    def health():
        with closing(connect()) as db:
            db.execute("SELECT id FROM people LIMIT 1").fetchone()
        return jsonify(ok=True)

    @app.get("/")
    def index():
        return render_template(
            "index.html", demo=demo, signed=session.get("user") in cfg["PEOPLE"]
        )

    @app.get("/login")
    def login():
        if demo:
            abort(404)
        return oidc.authorize_redirect(cfg["BASE_URL"] + "/callback")

    @app.get("/callback")
    def callback():
        if demo:
            abort(404)
        try:
            claims = oidc.authorize_access_token()["userinfo"]
        except (AuthlibBaseError, JoseError, RequestException, KeyError, ValueError):
            return render_template("error.html", denied=False), 400
        person = claims.get("sub")
        if claims.get("iss") != cfg["ISSUER"] or person not in cfg["PEOPLE"]:
            return render_template("error.html", denied=True), 403
        display = (
            claims.get("given_name")
            or claims.get("preferred_username")
            or claims.get("name")
        )
        if display:
            with closing(connect()) as db, db:
                db.execute(
                    "UPDATE people SET display=? WHERE id=?", (display[:32], person)
                )
        session.clear()
        session.permanent = True
        session["user"] = person
        return redirect("/")

    @app.post("/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    if demo:

        @app.post("/demo/<person>")
        def choose(person):
            if person not in cfg["PEOPLE"]:
                abort(403)
            session.clear()
            session["user"] = person
            return jsonify(ok=True)

    @app.post("/api/search")
    def search():
        q = request.json.get("q") if isinstance(request.json, dict) else None
        name = clean_name(q)
        results = [n for n in catalog.ORDER if n.startswith(name) and n != name][:15]
        return jsonify([catalog.card(n) for n in [name] + results])

    @app.post("/api/state")
    def state():
        person = session["user"]
        partner = next(p for p in cfg["PEOPLE"] if p != person)
        data = request.json
        if not isinstance(data, dict):
            abort(400)
        action = data.get("action")
        filters, seed = data.get("filters", {}), data.get("seed", 0)
        if (
            not isinstance(seed, int)
            or not isinstance(filters, dict)
            or any(filters.get(k, "") not in [""] + opts for k, opts in FILTERS.items())
            or not isinstance(filters.get("initial", ""), str)
            or len(filters.get("initial", "")) > 26
        ):
            abort(400)

        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE" if action else "BEGIN")

            def read(uid):
                display, profile, ranking = db.execute(
                    "SELECT display,profile,ranking FROM people WHERE id=?", (uid,)
                ).fetchone()
                return display, json.loads(profile), json.loads(ranking)

            me, profile, rank = read(person)
            them, other_profile, other_rank = read(partner)
            votes, other = ballot(db, person), ballot(db, partner)
            if action == "profile":
                profile = clean_profile(data.get("profile"))
                db.execute(
                    "UPDATE people SET profile=? WHERE id=?",
                    (json.dumps(profile), person),
                )
            elif action == "vote":
                name, vote = clean_name(data.get("name")), data.get("vote")
                if vote not in ("love", "maybe", "pass"):
                    abort(400)
                db.execute(
                    "INSERT INTO changes(person,name,previous) VALUES(?,?,?)",
                    (person, name, votes.get(name)),
                )
                db.execute(
                    "INSERT OR REPLACE INTO votes VALUES(?,?,?)", (person, name, vote)
                )
            elif action == "undo":
                last = db.execute(
                    "SELECT id,name,previous FROM changes WHERE person=? ORDER BY id DESC LIMIT 1",
                    (person,),
                ).fetchone()
                if last:
                    event, name, old = last
                    db.execute("DELETE FROM changes WHERE id=?", (event,))
                    db.execute(
                        "DELETE FROM votes WHERE person=? AND name=?", (person, name)
                    )
                    if old:
                        db.execute(
                            "INSERT INTO votes VALUES(?,?,?)", (person, name, old)
                        )
            elif action not in (None, "rank"):
                abort(400)
            votes = ballot(db, person)
            mutual = {n for n in votes if votes[n] == other.get(n) == "love"}
            overlap = [
                n
                for n in votes
                if n not in mutual
                and votes[n] != "pass"
                and other.get(n) in ("love", "maybe")
            ]
            if action == "rank":
                rank = data.get("rank")
                if (
                    not isinstance(rank, list)
                    or not all(isinstance(n, str) for n in rank)
                    or sorted(rank) != sorted(mutual)
                ):
                    abort(409)
                db.execute(
                    "UPDATE people SET ranking=? WHERE id=?", (json.dumps(rank), person)
                )
            undo = db.execute(
                "SELECT name FROM changes WHERE person=? ORDER BY id DESC LIMIT 1",
                (person,),
            ).fetchone()
        mine, theirs = ordered(rank, mutual), ordered(other_rank, mutual)
        ready = bool(mutual) and set(rank) == mutual
        both = ready and set(other_rank) == mutual
        # Only the random mix and its starting position live in the session.
        # Never put a partner's votes or the insertion schedule in the cookie.
        if session.get("mix_id") != seed:
            session.update(
                mix_id=seed, mix_salt=secrets.token_hex(16), mix_start=len(votes)
            )
        deck = catalog.recommend(
            [profile, other_profile],
            votes,
            other,
            filters,
            seed=f"{person}:{session['mix_salt']}:{seed}",
            position=max(0, len(votes) - session["mix_start"]),
        )
        records = {n: catalog.card(n) for n in votes}
        return jsonify(
            me=me,
            partner=them,
            profile=profile,
            partnerReady=bool(other_profile),
            votes=votes,
            history=list(votes),
            records=records,
            undo=undo and undo[0],
            rank=mine,
            ranked=ready,
            theirs=theirs if both else None,
            overlap=overlap,
            deck=deck,
            years=catalog.YEARS,
            total=len(catalog.NAMES),
        )

    return app


if __name__ == "__main__":
    from waitress import serve

    serve(
        create_app(),
        host=os.getenv("BIND", "127.0.0.1"),
        port=int(os.getenv("PORT", "8380")),
    )
