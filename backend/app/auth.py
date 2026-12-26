import hashlib
import hmac
import secrets
import sqlite3
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from .database import get_db
from .schemas import (
    SignupRequest,
    LoginRequest,
    EvalTokenRequest,
    UserProfile
)

router = APIRouter(prefix="/api", tags=["Authentication"])
security = HTTPBearer(auto_error=False)

TOKEN_LIFETIME = 86400

# Simulated delivery locations for evaluation
CITY_LOCATIONS = {
    "Hyderabad": (17.3850, 78.4867),
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567)
}


def hash_password(password):
    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        600000
    ).hex()

    return f"{salt}:{hashed}"


def verify_password(password, stored):
    if not stored:
        return False

    salt, expected = stored.split(":", 1)

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        600000
    ).hex()

    return hmac.compare_digest(actual, expected)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(user_id):
    token = secrets.token_urlsafe(32)

    with get_db() as db:
        db.execute(
            """INSERT INTO tokens
            (token_hash, user_id, expires_at)
            VALUES (?, ?, ?)""",
            (
                hash_token(token),
                user_id,
                int(time.time()) + TOKEN_LIFETIME
            )
        )

    return token


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required"
        )

    with get_db() as db:
        user = db.execute(
            """SELECT users.* FROM users
            JOIN tokens ON users.id = tokens.user_id
            WHERE tokens.token_hash = ?
            AND tokens.expires_at > ?""",
            (
                hash_token(credentials.credentials),
                int(time.time())
            )
        ).fetchone()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    result = dict(user)
    result.pop("password_hash", None)
    result["allergens"] = json.loads(result["allergens"])

    return result


@router.post("/auth/signup", status_code=201)
def signup(data: SignupRequest):
    user_id = str(uuid.uuid4())
    email = data.email.strip().lower()

    if "@" not in email:
        raise HTTPException(422, "Invalid email")

    password_hash = hash_password(data.password)

    try:
        with get_db() as db:
            db.execute(
                """INSERT INTO users
                (id, name, email, password_hash,
                 diet, allergens, city, budget,
                 address, lat, lng)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    data.name,
                    email,
                    password_hash,
                    data.diet,
                    json.dumps(data.allergens),
                    data.city,
                    data.budget,
                    data.address,
                    data.lat,
                    data.lng
                )
            )

    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email already registered")

    return {
        "token": issue_token(user_id),
        "user_id": user_id
    }


@router.post("/auth/login")
def login(data: LoginRequest):
    with get_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (data.email.strip().lower(),)
        ).fetchone()

    if not user or not verify_password(
        data.password, user["password_hash"]
    ):
        raise HTTPException(401, "Invalid email or password")

    return {
        "token": issue_token(user["id"]),
        "user_id": user["id"]
    }


@router.get("/profile")
def get_profile(user=Depends(get_current_user)):
    return user


@router.put("/profile")
def update_profile(
    data: UserProfile,
    user=Depends(get_current_user)
):
    with get_db() as db:
        db.execute(
            """UPDATE users SET
            diet=?, allergens=?, city=?, budget=?,
            address=?, lat=?, lng=?
            WHERE id=?""",
            (
                data.diet,
                json.dumps(data.allergens),
                data.city,
                data.budget,
                data.address,
                data.lat,
                data.lng,
                user["id"]
            )
        )

        # Invalidate previous checkout confirmations
        db.execute(
            """UPDATE order_previews
            SET used = 1
            WHERE user_id = ?""",
            (user["id"],)
        )

    return {"message": "Profile updated successfully"}


@router.post("/eval/token")
def create_eval_token(data: EvalTokenRequest):
    user_id = str(uuid.uuid4())

    profile = UserProfile(**data.model_dump())

    lat, lng = CITY_LOCATIONS[profile.city]

    address = f"Simulated delivery address, {profile.city}"

    with get_db() as db:
        db.execute(
            """INSERT INTO users
            (id, name, diet, allergens, city, budget,
             address, lat, lng)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                "Evaluation User",
                profile.diet,
                json.dumps(profile.allergens),
                profile.city,
                profile.budget,
                address,
                lat,
                lng
            )
        )

    return {"token": issue_token(user_id)}