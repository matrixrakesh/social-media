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
    valid_key = "unique-prod-secret-key-xyz-999-strong-012345"
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(DEV_INSECURE_SECRET_KEY, valid_db)
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings("short-key", valid_db)
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings("replace-with-local-dev-secret-key", valid_db)
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(valid_key, {**valid_db, "PASSWORD": ""})
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(valid_key, {**valid_db, "PASSWORD": "social_dev_password"})
    with pytest.raises(ImproperlyConfigured):
        validate_production_settings(valid_key, valid_db, ["*"])
    validate_production_settings(valid_key, valid_db, ["social.example.com"])

    import logging
    from config.settings.base import RedactSecretsFilter

    record = logging.LogRecord("apps", logging.INFO, "", 1, "Auth Bearer supersecret.jwt and ticket.my_secret_ticket", (), None)
    assert RedactSecretsFilter().filter(record) is True
    assert "supersecret.jwt" not in record.msg
    assert "my_secret_ticket" not in record.msg


@pytest.mark.django_db
def test_duplicate_registration_verification_policy_password_reset_and_mail_logging(settings, monkeypatch):
    client = APIClient()
    settings.REQUIRE_EMAIL_VERIFICATION = True

    reg_res = client.post(
        reverse("auth-register"),
        {
            "email": "bob@example.com",
            "username": "bob_dev",
            "password": "StrongPassword123!",
            "display_name": "Bob Dev",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert "/verify-email?token=" in mail.outbox[-1].body

    # Duplicate email and username rejected cleanly
    assert (
        client.post(
            reverse("auth-register"),
            {"email": "BOB@example.com", "username": "other_user", "password": "StrongPassword123!"},
            format="json",
        ).status_code
        == 400
    )
    assert (
        client.post(
            reverse("auth-register"),
            {"email": "bob2@example.com", "username": "Bob_Dev", "password": "StrongPassword123!"},
            format="json",
        ).status_code
        == 400
    )

    # Unverified login blocked when REQUIRE_EMAIL_VERIFICATION=True
    unverified_login = client.post(
        reverse("auth-login"),
        {"email": "bob@example.com", "password": "StrongPassword123!"},
        format="json",
    )
    assert unverified_login.status_code == 401

    # Resend verification sends a new verification email and verifies cleanly
    mail.outbox.clear()
    resend_res = client.post(reverse("auth-resend-verification"), {"email": "bob@example.com"}, format="json")
    assert resend_res.status_code == 200
    assert len(mail.outbox) == 1

    user = User.objects.get(email="bob@example.com")
    verify_token = dumps({"uid": user.pk, "email": user.email}, salt="email-verify")
    assert client.post(reverse("auth-verify-email"), {"token": verify_token}, format="json").status_code == 200
    assert client.post(reverse("auth-verify-email"), {"token": "invalid-token"}, format="json").status_code == 400

    # Password reset request builds reset link and rejects invalid confirm tokens
    mail.outbox.clear()
    reset_req = client.post(reverse("auth-password-reset"), {"email": "bob@example.com"}, format="json")
    assert reset_req.status_code == 200
    assert len(mail.outbox) == 1
    assert f"/reset-password?uid={user.pk}&token=" in mail.outbox[0].body

    assert (
        client.post(
            reverse("auth-password-reset-confirm"),
            {"uid": user.pk, "token": "bad-token", "new_password": "NewStrongPassword123!"},
            format="json",
        ).status_code
        == 400
    )

    from django.contrib.auth.tokens import default_token_generator

    reset_token = default_token_generator.make_token(user)
    assert (
        client.post(
            reverse("auth-password-reset-confirm"),
            {"uid": user.pk, "token": reset_token, "new_password": "NewStrongPassword123!"},
            format="json",
        ).status_code
        == 200
    )
    assert (
        client.post(
            reverse("auth-login"),
            {"email": "bob@example.com", "password": "NewStrongPassword123!"},
            format="json",
        ).status_code
        == 200
    )

    # Email send exception is logged without crashing registration
    def broken_send_mail(*args, **kwargs):
        raise RuntimeError("SMTP unavailable")

    monkeypatch.setattr("apps.accounts.views.send_mail", broken_send_mail)
    res_with_mail_err = client.post(
        reverse("auth-register"),
        {"email": "carol@example.com", "username": "carol_dev", "password": "StrongPassword123!"},
        format="json",
    )
    assert res_with_mail_err.status_code == 201
