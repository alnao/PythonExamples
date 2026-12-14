import os
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine, get_session
from app.models import Base, UserModel

SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

# Sessione PostgreSQL per richiesta (gli utenti sono nella tabella "users")
SessionDep = Annotated[Session, Depends(get_session)]


class User(BaseModel):
    username: str
    full_name: str | None = None


class Token(BaseModel):
    access_token: str
    token_type: str


class UserRegister(BaseModel):
    # lunghezze massime uguali a quelle delle colonne della tabella users
    username: str = Field(min_length=1, max_length=50)
    password: str
    full_name: str | None = Field(default=None, max_length=100)


class ServiceResponse(BaseModel):
    server_time: str
    message: str
    username: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Crea la tabella users se non esiste (i dati restano nel volume di PostgreSQL)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(title="FastAPI JWT Auth Example", lifespan=lifespan)

# Limite bcrypt: 72 byte
BCRYPT_MAX_PASSWORD_LENGTH = 72


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Tronca la password a 72 byte per la verifica (bcrypt limita a 72 byte)
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
        password_bytes = password_bytes[:BCRYPT_MAX_PASSWORD_LENGTH]
        plain_password = password_bytes.decode("utf-8", errors="ignore")
    # bcrypt.checkpw richiede bytes, non string
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def get_password_hash(password: str) -> str:
    # Valida che la password non superi i 72 byte di bcrypt
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > BCRYPT_MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password too long. Maximum length is {BCRYPT_MAX_PASSWORD_LENGTH} bytes. "
            f"Your password is {len(password_bytes)} bytes."
        )
    # Genera salt e hash la password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def get_user(session: Session, username: str) -> UserModel | None:
    return session.scalar(select(UserModel).where(UserModel.username == username))


def authenticate_user(session: Session, username: str, password: str) -> UserModel | None:
    user = get_user(session, username)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# Funzioni "def" (non async) dove si usa il database: FastAPI le esegue in un thread
# separato, così le query sincrone di SQLAlchemy non bloccano l'event loop
def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")  # type: ignore[assignment]
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(session, username)
    if user is None:
        raise credentials_exception
    return User(username=user.username, full_name=user.full_name)


@app.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, session: SessionDep) -> User:
    if get_user(session, user_data.username) is not None:
        raise HTTPException(status_code=400, detail="Username already registered")

    # Valida lunghezza password
    try:
        hashed_password = get_password_hash(user_data.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    session.add(
        UserModel(
            username=user_data.username,
            full_name=user_data.full_name,
            hashed_password=hashed_password,
        )
    )
    try:
        session.commit()
    except IntegrityError:
        # due registrazioni contemporanee con lo stesso username: vince il vincolo UNIQUE
        session.rollback()
        raise HTTPException(status_code=400, detail="Username already registered")
    return User(username=user_data.username, full_name=user_data.full_name)


@app.post("/token", response_model=Token)
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
) -> Token:
    user = authenticate_user(session, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    access_token = create_access_token(data={"sub": user.username})
    return Token(access_token=access_token, token_type="bearer")


@app.get("/me", response_model=User)
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user


@app.get("/service", response_model=ServiceResponse)
async def protected_service(
    current_user: Annotated[User, Depends(get_current_user)],
) -> ServiceResponse:
    """Esempio di endpoint protetto che richiede un JWT valido."""
    return ServiceResponse(
        server_time=datetime.now(UTC).isoformat(),
        message=f"Ciao {current_user.username}, il servizio autenticato funziona!",
        username=current_user.username,
    )


@app.get("/")
def root() -> dict:
    return {"message": "FastAPI JWT Auth example is running"}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
