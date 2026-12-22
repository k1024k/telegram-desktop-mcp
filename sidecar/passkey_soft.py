#!/usr/bin/env python3
"""Software WebAuthn authenticator for Telegram passkeys (no hardware needed).

Generates a local ES256 (P-256) key pair, registers it as a passkey on a
logged-in Telegram Desktop account through the MCP control channel
(account.initPasskeyRegistration + account.registerPasskey) and signs passkey
login assertions with the stored private key
(passkey_login_start(platform=false) + passkey_login_submit_assertion).

Usage:
  python sidecar/passkey_soft.py register [--account 0] [--state FILE]
  python sidecar/passkey_soft.py login [--state FILE] [--password PW]
  python sidecar/passkey_soft.py list [--account 0]
  python sidecar/passkey_soft.py delete [--state FILE] [--id ID]
  python sidecar/passkey_soft.py demo [--account 0] [--state FILE] [--password PW]

Environment:
  TDESKTOP_CONTROL_URL   default http://127.0.0.1:8797/control
  TDESKTOP_MCP_TOKEN     default testtoken

The state file (default: passkey_soft_state.json next to this script) stores
the private key PEM, credential id, user handle and passkey id. It is test
material: anyone with the file can log in to the account with that passkey
until the passkey is deleted from the account.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import urllib.request

from Crypto.Hash import SHA256
from Crypto.PublicKey import ECC
from Crypto.Signature import DSS

CONTROL_URL = os.environ.get("TDESKTOP_CONTROL_URL", "http://127.0.0.1:8797/control")
TOKEN = os.environ.get("TDESKTOP_MCP_TOKEN", "testtoken")
ORIGIN = "https://telegram.org"
DEFAULT_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "passkey_soft_state.json")


def b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def cbor_head(major: int, value: int) -> bytes:
    if value < 24:
        return bytes([(major << 5) | value])
    if value < 0x100:
        return bytes([(major << 5) | 24, value])
    if value < 0x10000:
        return bytes([(major << 5) | 25]) + value.to_bytes(2, "big")
    if value < 0x100000000:
        return bytes([(major << 5) | 26]) + value.to_bytes(4, "big")
    return bytes([(major << 5) | 27]) + value.to_bytes(8, "big")


def cbor_encode(obj) -> bytes:
    if isinstance(obj, bool):
        return b"\xf5" if obj else b"\xf4"
    if isinstance(obj, int):
        if obj >= 0:
            return cbor_head(0, obj)
        return cbor_head(1, -1 - obj)
    if isinstance(obj, bytes):
        return cbor_head(2, len(obj)) + obj
    if isinstance(obj, str):
        data = obj.encode("utf-8")
        return cbor_head(3, len(data)) + data
    if isinstance(obj, list):
        return cbor_head(4, len(obj)) + b"".join(cbor_encode(x) for x in obj)
    if isinstance(obj, dict):
        items = sorted(obj.items(), key=lambda kv: cbor_encode(kv[0]))
        return cbor_head(5, len(items)) + b"".join(
            cbor_encode(k) + cbor_encode(v) for k, v in items
        )
    raise TypeError(f"unsupported CBOR type: {type(obj)}")


def control(command: str, args: dict, timeout: float = 40.0) -> dict:
    payload = json.dumps({"command": command, "args": args}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        CONTROL_URL,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + TOKEN},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"control request failed: {exc}"}


def client_data(kind: str, challenge_b64: str) -> bytes:
    return json.dumps(
        {
            "type": kind,
            "challenge": challenge_b64,
            "origin": ORIGIN,
            "crossOrigin": False,
        },
        separators=(",", ":"),
    ).encode("utf-8")


def cose_public_key(key) -> bytes:
    x = int(key.pointQ.x).to_bytes(32, "big")
    y = int(key.pointQ.y).to_bytes(32, "big")
    # COSE_Key: kty=EC2(2), alg=ES256(-7), crv=P-256(1), x, y
    return cbor_encode({1: 2, 3: -7, -1: 1, -2: x, -3: y})


def registration_auth_data(rp_id: str, credential_id: bytes, key) -> bytes:
    rp_id_hash = hashlib.sha256(rp_id.encode("utf-8")).digest()
    flags = bytes([0x45])  # UP | UV | AT
    sign_count = (0).to_bytes(4, "big")
    aaguid = b"\x00" * 16
    cred_len = len(credential_id).to_bytes(2, "big")
    return (
        rp_id_hash
        + flags
        + sign_count
        + aaguid
        + cred_len
        + credential_id
        + cose_public_key(key)
    )


def assertion_auth_data(rp_id: str, sign_count: int) -> bytes:
    rp_id_hash = hashlib.sha256(rp_id.encode("utf-8")).digest()
    flags = bytes([0x05])  # UP | UV
    return rp_id_hash + flags + sign_count.to_bytes(4, "big")


def load_state(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def save_state(path: str, state: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=1)


def print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=1))


def cmd_register(args) -> int:
    started = control("passkey_register_start", {"account_index": args.account})
    if not started.get("ok"):
        print_json(started)
        return 1
    options = started["result"]
    rp_id = options.get("rp_id") or "telegram.org"
    challenge_b64 = options["challenge"]
    user_handle = options.get("user_handle", "")
    algs = [item.get("alg") for item in options.get("pub_key_cred_params", [])]
    if -7 not in algs:
        print(f"warning: server options do not list ES256 (-7): {algs}", file=sys.stderr)

    key = ECC.generate(curve="P-256")
    credential_id = os.urandom(32)
    auth_data = registration_auth_data(rp_id, credential_id, key)
    attestation_object = cbor_encode(
        {"fmt": "none", "attStmt": {}, "authData": auth_data}
    )
    client_data_json = client_data("webauthn.create", challenge_b64)

    submitted = control(
        "passkey_register_submit",
        {
            "account_index": args.account,
            "credential_id": b64u(credential_id),
            "client_data_json": client_data_json.decode("utf-8"),
            "attestation_object": b64u(attestation_object),
        },
    )
    print_json(submitted)
    if not submitted.get("ok"):
        return 1
    result = submitted["result"]
    state = {
        "account_index": args.account,
        "credential_id": b64u(credential_id),
        "user_handle": user_handle,
        "rp_id": rp_id,
        "passkey_id": result.get("id"),
        "passkey_name": result.get("name"),
        "sign_count": 0,
        "private_key_pem": key.export_key(format="PEM"),
    }
    save_state(args.state, state)
    print(f"state saved: {args.state} (passkey_id={state['passkey_id']})")
    return 0


def cmd_login(args) -> int:
    state = load_state(args.state)
    started = control("passkey_login_start", {"platform": False})
    if not started.get("ok"):
        print_json(started)
        return 1
    options = started["result"]
    rp_id = options.get("rp_id") or state["rp_id"]
    challenge_b64 = options["challenge"]
    login_account = options.get("account_index")

    key = ECC.import_key(state["private_key_pem"])
    sign_count = int(state.get("sign_count", 0)) + 1
    auth_data = assertion_auth_data(rp_id, sign_count)
    client_data_json = client_data("webauthn.get", challenge_b64)
    digest = hashlib.sha256(client_data_json).digest()
    signature = DSS.new(key, "fips-186-3", encoding="der").sign(
        SHA256.new(auth_data + digest)
    )

    submitted = control(
        "passkey_login_submit_assertion",
        {
            "client_data_json": client_data_json.decode("utf-8"),
            "credential_id": state["credential_id"],
            "authenticator_data": b64u(auth_data),
            "signature": b64u(signature),
            "user_handle": state["user_handle"],
        },
    )
    state["sign_count"] = sign_count
    save_state(args.state, state)
    print_json(submitted)

    if not submitted.get("ok"):
        return 1
    result = submitted["result"]
    if result.get("status") == "password_needed":
        if not args.password:
            print("password_needed: pass --password <cloud password> to finish login")
            return 2
        finished = control("passkey_login_submit_password", {"password": args.password})
        print_json(finished)
        return 0 if finished.get("ok") else 1
    if result.get("status") == "success":
        return 0
    print(f"unexpected status: {result.get('status')} (temp account {login_account})")
    return 1


def cmd_list(args) -> int:
    result = control("passkey_list", {"account_index": args.account})
    print_json(result)
    return 0 if result.get("ok") else 1


def cmd_delete(args) -> int:
    passkey_id = args.id
    if not passkey_id:
        state = load_state(args.state)
        passkey_id = state.get("passkey_id")
    if not passkey_id:
        print("no passkey id: pass --id or register first", file=sys.stderr)
        return 1
    result = control("passkey_delete", {"account_index": args.account, "id": passkey_id})
    print_json(result)
    return 0 if result.get("ok") else 1


def cmd_demo(args) -> int:
    if cmd_register(args) != 0:
        return 1
    code = cmd_login(args)
    if code == 2:
        control("passkey_login_cancel", {})
        print("login cancelled (password required)")
    deleted = cmd_delete(args)
    return 0 if (code == 0 and deleted == 0) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p, with_state=True, with_password=False):
        p.add_argument("--account", type=int, default=0)
        if with_state:
            p.add_argument("--state", default=DEFAULT_STATE)
        if with_password:
            p.add_argument("--password", default="")

    p = sub.add_parser("register")
    add_common(p)
    p.set_defaults(func=cmd_register)

    p = sub.add_parser("login")
    add_common(p, with_password=True)
    p.set_defaults(func=cmd_login)

    p = sub.add_parser("list")
    add_common(p, with_state=False)
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("delete")
    add_common(p)
    p.add_argument("--id", default="")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("demo")
    add_common(p, with_password=True)
    p.set_defaults(func=cmd_demo)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
