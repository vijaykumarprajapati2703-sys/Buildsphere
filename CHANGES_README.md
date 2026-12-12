# BuildSphere (formerly SmartBuild / SBH) — Changes Made

## Latest fixes (this session)
- **Login card "un-clickable" bug**: the global `.card:hover { transform:
  translateY(-30px); }` rule in `base.html` was also applying to the login card
  (and register/forgot-password/reset-password/OTP cards, which all use Bootstrap's
  `card` class). Hovering near the Sign In button made the whole card slide upward,
  so the cursor ended up over empty space instead of the button/links — they became
  impossible to click. Scoped the hover-lift effect to skip `.login-card`,
  `.register-card`, `.otp-card`, and `.glass-card` (admin login) so those buttons are
  always clickable.
- **Blocked homeowners/contractors stayed visible in "Manage Homeowners" / "Manage
  Contractors"**: blocking a user only flipped `is_blocked=True`; both admin list
  pages still queried *all* users of that type, so blocked accounts never disappeared
  (they just showed an "Unblock" button in place). The dedicated "Blocked Users"
  (`kali`) page already existed for unblocking. Fixed `managehomeowners` /
  `managecontractors` views to only list accounts with `is_blocked=False`, so a
  blocked homeowner/contractor now immediately drops off those pages and shows up
  only in Blocked Users, from where the admin can unblock them.

## Bugs fixed
- **Login crash/wrong redirect**: `login()` redirected to `homeownerdash` on invalid
  credentials instead of back to `login` (and could crash for unrecognized accounts).
  Rewritten to cleanly check credentials and redirect to `login` on failure.
- **Plain-text passwords**: passwords were stored and compared as raw text
  (`LoginInfo.objects.get(username=..., password=...)`). Now passwords are hashed with
  Django's `make_password` / `check_password` (PBKDF2) everywhere — register, login,
  admin login, and both "change password" views.
- **`adminchangepass` view (mainapp)**: used an undefined variable `adminid` and a typo'd
  field `passwoed` (model field is actually `password`) — this would have crashed every
  time. Fixed to read the admin id from the session and use the correct field.
- **`adminapp/views.py` was importing the wrong `UserInfo` model.** There were two
  different `UserInfo` models in the project (`mainapp.models.UserInfo` and
  `adminapp.models.UserInfo`, which pointed at Django's built-in `User` model instead of
  the app's own `LoginInfo`). The admin dashboard, "Manage Homeowners/Contractors" and
  block/unblock pages all queried `login__usertype`, which only exists on
  `mainapp.models.UserInfo` — so these pages would throw `FieldError` as soon as you
  opened them. Now `adminapp/views.py` consistently uses `mainapp.models.UserInfo`.
- **Duplicate view functions**: `block_homeowner` and `unblock_homeowner` were each
  defined twice in `adminapp/views.py` (the second definition silently overrode the
  first), referencing non-existent fields like `homeowner.is_active` / `is_blocked` on
  the wrong model. Cleaned up into one correct implementation per action, all using a
  new `LoginInfo.is_blocked` field.
- **`unblock_contractor`** checked `request.user.is_authenticated` / `request.user.login`
  — but this project doesn't use Django's built-in auth login anywhere else (it uses
  custom session keys like `request.session['adminid']`), so this check always failed.
  Now it uses the same session check as every other admin view.
- **Block/unblock now actually works end-to-end**: added `LoginInfo.is_blocked`,
  wired up Block/Unblock buttons in `managehomeowners.html` / `managecontractors.html`
  (previously always showed "Block" even for already-blocked accounts, and had a broken
  duplicated `<td>` in the HTML), and **login is now denied for blocked accounts**.
- **Missing `adminapp` migrations folder content** — `adminapp` had no initial migration,
  so `manage.py migrate` would never create its table. Generated `0001_initial.py`.
- Removed a stray, unused duplicate `myproject/` folder that wasn't referenced anywhere.
- Hardened the `contact` view so a failing SMS API call doesn't crash the enquiry form.

## New feature: Email + OTP verification (register & login)
- **Register**: after submitting the form, an account is created as unverified and a
  6-digit OTP is emailed to the address entered. The user is taken to a "Verify your
  email" page; entering the correct code marks the account verified and sends them to
  login. Codes expire after 10 minutes and can be resent.
- **Login**: after the username/password are confirmed, a second 6-digit OTP is emailed
  for two-factor verification. The user is taken to a verification page; the correct
  code logs them into their homeowner/contractor dashboard. If an account was never
  email-verified, a fresh registration OTP is sent automatically.
- New `OTP` model (`mainapp/models.py`) stores the code, purpose (`register`/`login`),
  creation time, and used/unused state. New `LoginInfo.is_verified` field tracks whether
  the email has been confirmed.
- New URLs: `/verify-register-otp/`, `/resend-register-otp/`, `/verify-login-otp/`,
  `/resend-login-otp/`.
- New template: `mainapp/templates/verify_otp.html` (matches the existing login/register
  visual style).

## Setting up real email sending
By default, OTP emails are printed to the terminal/console (`EMAIL_BACKEND` is set to
Django's console backend in `SBH/settings.py`) — this lets you test the whole flow with
zero setup; just check your terminal for the code after registering/logging in.

To send real emails via Gmail:
1. Turn on 2-Step Verification on the Gmail account you want to send from.
2. Create an **App Password**: https://myaccount.google.com/apppasswords
3. Set these environment variables before running the server (or hardcode them in
   `SBH/settings.py` if you prefer — just don't commit real credentials):

   ```
   set EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   set EMAIL_HOST_USER=youraddress@gmail.com
   set EMAIL_HOST_PASSWORD=your16characterapppassword
   ```

   (On macOS/Linux use `export` instead of `set`.)

No code changes are needed — `settings.py` already reads these from the environment.

## Running the project
```
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # optional, for Django admin
python manage.py runserver
```
Note: since passwords are now hashed, any accounts that already existed in your old
`db.sqlite3` before this change will no longer be able to log in (their stored
passwords are plain text, not hashes) — they'll need to re-register, or you can rehash
them manually in the Django shell with `from django.contrib.auth.hashers import
make_password`.
