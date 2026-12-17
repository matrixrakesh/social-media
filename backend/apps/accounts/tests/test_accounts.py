from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ImproperlyConfigured
from django.core.signing import dumps
from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from config.settings.base import DEV_INSECURE_SECRET_KEY, validate_production_settings

User = get_user_model()


@pytest.mark.django_db
def test_register_verify_login_refresh_logout_and_deactivate():
    client = APIClient()
    reg_res = client.post(
        reverse("auth-register"),
        {
            "email": "Alice@Example.com",
            "username": "Alice_1",
            "password": "StrongPassword123!",
            "display_name": "Alice Rivera",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert reg_res.json()["email"] == "alice@example.com"
    assert reg_res.json()["username"] == "alice_1"
    assert reg_res.json()["is_email_verified"] is False
    assert len(mail.outbox) == 1

    user = User.objects.get(email="alice@example.com")
    verify_token = dumps({"uid": user.pk, "email": user.email}, salt="email-verify")
    ver_res = client.post(reverse("auth-verify-email"), {"token": verify_token}, format="json")
    assert ver_res.status_code == 200
    user.refresh_from_db()
    assert user.is_email_verified is True

    root_res = client.get(reverse("api-root"))
    assert root_res.status_code == 200
    assert root_res.json()["version"] == "v1"

    login_res = client.post(
        reverse("auth-login"),
        {"email": "alice@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert login_res.status_code == 200
    access = login_res.json()["access"]
    assert "refresh" not in login_res.json()
    refresh_cookie = login_res.cookies["refresh_token"]
    assert refresh_cookie["httponly"] is True

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_res = client.get(reverse("auth-me"))
    assert me_res.status_code == 200
    assert me_res.json()["display_name"] == "Alice Rivera"

    # Refresh rotates cookie cleanly
    client.credentials()
    client.cookies["refresh_token"] = refresh_cookie.value
    ref_res = client.post(reverse("auth-token-refresh"))
    assert ref_res.status_code == 200
    new_access = ref_res.json()["access"]
    rotated_cookie = ref_res.cookies["refresh_token"].value

    # Replay old token fails with 401
    client.cookies["refresh_token"] = refresh_cookie.value
    assert client.post(reverse("auth-token-refresh")).status_code == 401

    # Deactivate account blocks subsequent logins
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {new_access}")
    client.cookies["refresh_token"] = rotated_cookie
    deact_res = client.post(reverse("auth-deactivate"))
    assert deact_res.status_code == 204
    client.credentials()
    assert (
        client.post(
            reverse("auth-login"),
            {"email": "alice@example.com", "password": "StrongPassword123!"},
            format="json",
        ).status_code
        == 401
    )


def test_production_settings_validation():
    valid_db = {"NAME": "social_media_db", "USER": "social_user", "PASSWORD": "prod-strong-password", "HOST": "pg.internal"}
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(DEV_INSECURE_SECRET_KEY, valid_db)
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings("unique-prod-secret-key-xyz-999", {**valid_db, "PASSWORD": ""})
    validate_production_settings("unique-prod-secret-key-xyz-999", valid_db)
