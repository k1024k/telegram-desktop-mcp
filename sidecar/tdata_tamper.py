#!/usr/bin/env python3
"""Decrypt/re-encrypt tdata local files and optionally tamper the MTP auth key.

Used to build a tdata folder whose key_data is valid (so parsing succeeds)
but whose MTP auth key is corrupted (so the server answers 401 on verify).
"""
import hashlib
import os
import shutil
import struct
import sys

from Crypto.Cipher import AES

TDF_MAGIC = b'TDF$'
DBI_MTP_AUTHORIZATION = 0x4B


def qbytearray(data: bytes, pos: int):
    (length,) = struct.unpack_from('>I', data, pos)
    pos += 4
    if length == 0xFFFFFFFF:
        return None, pos
    return data[pos:pos + length], pos + length


def pack_qbytearray(value: bytes) -> bytes:
    return struct.pack('>I', len(value)) + value


def read_tdf_file(path: str):
    raw = open(path, 'rb').read()
    assert raw[:4] == TDF_MAGIC, f'bad magic in {path}'
    (version,) = struct.unpack_from('<i', raw, 4)
    body = raw[8:]
    data_size = len(body) - 16
    assert data_size >= 0, f'file too small: {path}'
    data = body[:data_size]
    stored_md5 = body[data_size:]
    md5 = hashlib.md5()
    md5.update(data)
    md5.update(struct.pack('<i', data_size))
    md5.update(struct.pack('<i', version))
    md5.update(TDF_MAGIC)
    assert md5.digest() == stored_md5, f'bad md5 in {path}'
    return version, data


def write_tdf_file(path: str, version: int, data: bytes) -> None:
    md5 = hashlib.md5()
    md5.update(data)
    md5.update(struct.pack('<i', len(data)))
    md5.update(struct.pack('<i', version))
    md5.update(TDF_MAGIC)
    with open(path, 'wb') as f:
        f.write(TDF_MAGIC)
        f.write(struct.pack('<i', version))
        f.write(data)
        f.write(md5.digest())


def prepare_aes_oldmtp(prefix16: bytes, local_key: bytes):
    # AuthKey::prepareAES_oldmtp(msgKey, aesKey, aesIV, send=false) -> x = 8
    x = 8
    sha1_a = hashlib.sha1(prefix16 + local_key[x:x + 32]).digest()
    sha1_b = hashlib.sha1(
        local_key[32 + x:48 + x] + prefix16 + local_key[48 + x:64 + x]
    ).digest()
    sha1_c = hashlib.sha1(local_key[64 + x:96 + x] + prefix16).digest()
    sha1_d = hashlib.sha1(prefix16 + local_key[96 + x:128 + x]).digest()
    key = sha1_a[:8] + sha1_b[8:20] + sha1_c[4:16]
    iv = sha1_a[8:20] + sha1_b[:8] + sha1_c[16:20] + sha1_d[:8]
    assert len(key) == 32 and len(iv) == 32
    return key, iv


def ige_encrypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    aes = AES.new(key, AES.MODE_ECB)
    out = bytearray()
    c_prev = iv[:16]
    p_prev = iv[16:]
    for i in range(0, len(data), 16):
        p = data[i:i + 16]
        x = bytes(a ^ b for a, b in zip(p, c_prev))
        c = aes.encrypt(x)
        c = bytes(a ^ b for a, b in zip(c, p_prev))
        out += c
        p_prev = p
        c_prev = c
    return bytes(out)


def ige_decrypt(data: bytes, key: bytes, iv: bytes) -> bytes:
    aes = AES.new(key, AES.MODE_ECB)
    out = bytearray()
    c_prev = iv[:16]
    p_prev = iv[16:]
    for i in range(0, len(data), 16):
        c = data[i:i + 16]
        x = bytes(a ^ b for a, b in zip(c, p_prev))
        p = aes.decrypt(x)
        p = bytes(a ^ b for a, b in zip(p, c_prev))
        out += p
        p_prev = p
        c_prev = c
    return bytes(out)


def decrypt_local(encrypted: bytes, local_key: bytes) -> bytes:
    assert len(encrypted) > 16 and len(encrypted) % 16 == 0, len(encrypted)
    prefix = encrypted[:16]
    ciphertext = encrypted[16:]
    key, iv = prepare_aes_oldmtp(prefix, local_key)
    plain = ige_decrypt(ciphertext, key, iv)
    assert hashlib.sha1(plain).digest()[:16] == prefix, 'bad decrypt prefix'
    (data_len,) = struct.unpack_from('<I', plain, 0)
    assert 4 <= data_len <= len(plain), data_len
    return plain[4:data_len]


def encrypt_local(content: bytes, local_key: bytes) -> bytes:
    size = 4 + len(content)
    padded = bytearray(struct.pack('<I', size) + content)
    if len(padded) % 16:
        padded += os.urandom(16 - (len(padded) % 16))
    prefix = hashlib.sha1(bytes(padded)).digest()[:16]
    key, iv = prepare_aes_oldmtp(prefix, local_key)
    ciphertext = ige_encrypt(bytes(padded), key, iv)
    return prefix + ciphertext


def derive_local_key(salt: bytes, encrypted_key: bytes) -> bytes:
    # CreateLocalKey(empty, salt): hash = SHA512(salt || salt), PBKDF2 1 iter
    hashed = hashlib.sha512(salt + salt).digest()
    local_key = hashlib.pbkdf2_hmac('sha512', hashed, salt, 1, 256)
    return decrypt_local(encrypted_key, local_key)


def read_key_file(tdata_dir: str):
    names = [
        n for n in os.listdir(tdata_dir)
        if n.startswith('key_') and n.endswith('s') and len(n) > 5
    ]
    assert len(names) == 1, names
    data_name = names[0][4:-1]
    version, data = read_tdf_file(os.path.join(tdata_dir, names[0]))
    open_salt, pos = qbytearray(data, 0)
    open_key_encrypted, pos = qbytearray(data, pos)
    info_encrypted, pos = qbytearray(data, pos)
    return data_name, version, open_salt, open_key_encrypted, info_encrypted


def account_file_part(data_name: str, source_index: int) -> str:
    account_name = data_name if source_index == 0 else f'{data_name}#{source_index + 1}'
    digest = hashlib.md5(account_name.encode('utf-8')).digest()
    key = int.from_bytes(digest[:8], 'little')
    chars = []
    for _ in range(16):
        v = key & 0xF
        chars.append(chr(ord('0') + v) if v < 10 else chr(ord('A') + v - 10))
        key >>= 4
    return ''.join(chars)


def parse_auth(serialized: bytes):
    pos = 0
    legacy_user, legacy_dc = struct.unpack_from('>ii', serialized, pos)
    pos += 8
    if ((legacy_user & 0xFFFFFFFF) << 32 | (legacy_dc & 0xFFFFFFFF)) == 0xFFFFFFFFFFFFFFFF:
        (user_id,) = struct.unpack_from('>Q', serialized, pos)
        pos += 8
        (dc_id,) = struct.unpack_from('>i', serialized, pos)
        pos += 4
    else:
        user_id = legacy_user & 0xFFFFFFFF
        dc_id = legacy_dc
    keys = []
    for _ in range(2):
        (n,) = struct.unpack_from('>i', serialized, pos)
        pos += 4
        group = []
        for _ in range(n):
            (kdc,) = struct.unpack_from('>i', serialized, pos)
            pos += 4
            key = bytearray(serialized[pos:pos + 256])
            pos += 256
            group.append((kdc, key))
        keys.append(group)
    assert pos == len(serialized), (pos, len(serialized))
    return user_id, dc_id, keys, serialized[:8] + serialized[8:]  # keep layout info


def build_auth(serialized: bytes, keys) -> bytes:
    # Rebuild serialized payload with the (possibly modified) keys.
    pos = 0
    legacy_user, legacy_dc = struct.unpack_from('>ii', serialized, pos)
    pos += 8
    if ((legacy_user & 0xFFFFFFFF) << 32 | (legacy_dc & 0xFFFFFFFF)) == 0xFFFFFFFFFFFFFFFF:
        prefix = serialized[:20]
        pos = 20
    else:
        prefix = serialized[:8]
        pos = 8
    out = bytearray(prefix)
    for group in keys:
        out += struct.pack('>i', len(group))
        for kdc, key in group:
            out += struct.pack('>i', kdc)
            out += bytes(key)
    return bytes(out)


def decrypt_mtp_file(tdata_dir: str, data_name: str, source_index: int, local_key: bytes):
    part = account_file_part(data_name, source_index)
    path = os.path.join(tdata_dir, part + 's')
    version, data = read_tdf_file(path)
    encrypted, pos = qbytearray(data, 0)
    assert pos == len(data), (pos, len(data))
    content = decrypt_local(encrypted, local_key)
    blocks = []
    bpos = 0
    while bpos < len(content):
        (block_id,) = struct.unpack_from('>I', content, bpos)
        bpos += 4
        value, bpos = qbytearray(content, bpos)
        blocks.append((block_id, value))
    return part, version, blocks


def encrypt_mtp_file_with_key(tdata_dir: str, part: str, version: int, blocks, local_key: bytes) -> None:
    content = bytearray()
    for block_id, value in blocks:
        content += struct.pack('>I', block_id)
        content += pack_qbytearray(value)
    encrypted = encrypt_local(bytes(content), local_key)
    data = pack_qbytearray(encrypted)
    write_tdf_file(os.path.join(tdata_dir, part + 's'), version, data)


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    tamper = len(sys.argv) > 3 and sys.argv[3] == 'tamper'
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    data_name, key_version, open_salt, open_key_enc, info_enc = read_key_file(src)
    key_file_name = f'key_{data_name}s'
    shutil.copyfile(os.path.join(src, key_file_name), os.path.join(dst, key_file_name))
    local_key = derive_local_key(open_salt, open_key_enc)
    print('data_name', data_name, 'local_key_len', len(local_key))
    part, version, blocks = decrypt_mtp_file(src, data_name, 0, local_key)
    print('account file', part, 'blocks', [(hex(b), len(v)) for b, v in blocks])
    auth_index = next(i for i, (b, _) in enumerate(blocks) if b == DBI_MTP_AUTHORIZATION)
    auth = blocks[auth_index][1]
    user_id, dc_id, keys, _ = parse_auth(auth)
    print('user_id', user_id, 'dc', dc_id, 'keys', [[(d, len(k)) for d, k in g] for g in keys])
    rebuilt = build_auth(auth, keys)
    assert rebuilt == auth, 'rebuild mismatch'
    if tamper:
        kdc, key = keys[0][0]
        original_first_byte = key[0]
        key[0] ^= 0xFF
        keys[0][0] = (kdc, key)
        blocks[auth_index] = (DBI_MTP_AUTHORIZATION, build_auth(auth, keys))
        print('tampered first auth key byte (dc', kdc, ')')
    else:
        # round-trip check: re-encrypt unchanged and decrypt again
        encrypt_mtp_file_with_key(dst, part, version, blocks, local_key)
        part2, version2, blocks2 = decrypt_mtp_file(dst, data_name, 0, local_key)
        assert blocks2 == blocks and part2 == part and version2 == version
        print('round-trip ok')
        return
    encrypt_mtp_file_with_key(dst, part, version, blocks, local_key)
    part2, version2, blocks2 = decrypt_mtp_file(dst, data_name, 0, local_key)
    assert blocks2[auth_index][0] == DBI_MTP_AUTHORIZATION
    uid2, dc2, keys2, _ = parse_auth(blocks2[auth_index][1])
    assert uid2 == user_id and dc2 == dc_id
    assert keys2[0][0][1][0] == (original_first_byte ^ 0xFF)
    print('tampered tdata written to', dst)


if __name__ == '__main__':
    main()
