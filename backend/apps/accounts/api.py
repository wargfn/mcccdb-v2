"""Session-cookie + CSRF authentication endpoints for the first-party React SPA."""

from __future__ import annotations

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from ninja import Router, Schema
from ninja.errors import HttpError

router = Router()


class CsrfOut(Schema):
    csrf_token: str


class LoginIn(Schema):
    username: str
    password: str


class UserOut(Schema):
    id: int
    username: str
    email: str
    reputation: int
    is_staff: bool
    is_faq_editor: bool
    owned_pack_codes: list[str]
    subscribed_custom_pack_codes: list[str]


class AuthStatusOut(Schema):
    authenticated: bool
    user: UserOut | None = None


def _serialize_user(user) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        reputation=user.reputation,
        is_staff=user.is_staff,
        is_faq_editor=user.is_faq_editor,
        owned_pack_codes=list(user.owned_packs.values_list("code", flat=True)),
        subscribed_custom_pack_codes=list(
            user.subscribed_custom_packs.values_list("code", flat=True)
        ),
    )


@router.get("/csrf", response=CsrfOut)
def get_csrf_token(request):
    """Issue/ensure a CSRF cookie for the SPA."""
    return CsrfOut(csrf_token=get_token(request))


@router.get("/me", response=AuthStatusOut)
def current_user(request):
    """Return the currently authenticated user (or anonymous status)."""
    if not request.user.is_authenticated:
        return AuthStatusOut(authenticated=False, user=None)
    return AuthStatusOut(authenticated=True, user=_serialize_user(request.user))


@router.post("/login", response=UserOut)
def login_session(request, payload: LoginIn):
    """Authenticate with username/password and establish an HttpOnly session cookie."""
    user = authenticate(request, username=payload.username, password=payload.password)
    if user is None:
        raise HttpError(401, "Invalid username or password.")
    login(request, user)
    return _serialize_user(user)


@router.post("/logout", response={204: None})
def logout_session(request):
    """Terminate the current session."""
    logout(request)
    return 204, None
