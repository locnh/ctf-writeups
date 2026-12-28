---
title: forensics/ridiculed
platform: HTB
event: swisspost-cybersec
category: forensics
tags: [pcap, kerberos, as-rep-roasting, hashcat, active-directory, smb]
status: solved
difficulty: 4
---

# Ridiculed

**Flag:** `HTB{4uth_s3rver_r3sp0nce_r04st1ng!!_REDACTED}`

**Difficulty:** 🌶️🌶️🌶️🌶️ (4/5)

**Solve script:** none (manual steps)

## Summary

The input is one packet capture, `capture.pcap` (338 KB), in a zip protected with the usual HTB forensics password (`hackthebox`). The capture has 273 packets, and all traffic is between two hosts: `192.168.56.105` (the attacker) and `192.168.56.104`, the domain controller `WIN-FLV7AUKV7S3` of the domain `AD.FORENPACK.HTB`. DNS, Kerberos (88), LDAP (389) and SMB (445) are present.

The attacker runs an AS-REP roasting tool. There is one AS-REQ for `aduser1` with no pre-authentication, and the AS-REP comes back with etype 23 (RC4-HMAC). RC4-HMAC uses the NT hash as the key, so the reply can be cracked offline. `hashcat -m 18200` with `rockyou.txt` recovers `aduser1:misskatie216`.

The LDAP session after the bind is GSS-API sealed, so the LDAP data cannot be read from the capture. The challenge endpoint `154.57.164.75:37815` is not a text service: it is SMB (Samba 4.19.6). Logging in with the cracked credentials lists a share named `flag` with `flag.txt`, and the flag is in that file.

## Attack chain

1. **Recon.** The attacker resolves the DC with DNS (`_ldap._tcp...WIN-FLV7AUKV7S3.ad.forenpack.htb`, `WIN-FLV7AUKV7S3.ad.forenpack.htb`) and connects to the DC on 88, 389 and 445.
2. **AS-REP roasting.** An AS-REQ for `aduser1` is sent without `PA-ENC-TIMESTAMP`, so the KDC replies with an AS-REP encrypted with the user's key (etype 23). The tool is noisy, as the description says: one AS-REP plus a lot of LDAP.
3. **Offline crack.** The AS-REP `enc-part` (260 bytes) is turned into a `$krb5asrep$23$...` hash and cracked with hashcat mode 18200 and rockyou. Password: `misskatie216`.
4. **Verification.** The AS-REP decrypts with the NT hash of the password (MD4 of the UTF-16LE password) and the resulting TGT is valid.
5. **Use of the credentials.** The endpoint is SMB. `aduser1:misskatie216` logs in, and the `flag` share holds `flag.txt`.

## Code analysis

none (no source provided)

## Steps

1. Extract the archive with the HTB forensics password:

   ```
   unzip -P hackthebox a21bac8e-36c2-4d4d-a9ef-8a8423f66f5d.zip -d src
   ```

   `tshark` and `scapy` are not installed on this machine, so the capture was parsed with a small standard-library script. The script prints the conversations: 192.168.56.105 -> 192.168.56.104 on 53, 88, 389 and 445, plus a large LDAP stream.

2. Look at the Kerberos stream (port 88). Reassemble the TCP stream in sequence order and parse the records:

   ```
   AS-REQ cname= aduser1 realm= ad.forenpack.htb padata present= True
   AS-REP cname= aduser1 crealm= AD.FORENPACK.HTB enc etype= 23 kvno= 2
   cipher len= 260
   ```

   The AS-REQ for `aduser1` has no pre-authentication data, and the reply is etype 23 (RC4-HMAC).

   The server stream contains a 6-byte all-zero segment with the same sequence number as the real 1460-byte segment. The reassembly must keep the longer segment for that sequence number, otherwise the 4-byte length prefix and the AS-REP are lost.

3. Build the hashcat 18200 hash from the `enc-part` cipher (260 bytes). The first 16 bytes are the checksum and the rest is the RC4 ciphertext:

   ```
   $krb5asrep$23$aduser1@AD.FORENPACK.HTB:983ca6b9996edd3d151614bb3582880c$7d9ddff8...
   ```

4. Crack it with rockyou:

   ```
   hashcat -m 18200 -a 0 asrep.hash rockyou.txt --potfile-path potfile -o cracked.txt
   ```

   Result: `...:misskatie216`.

5. (Optional) Verify the password by decrypting the AS-REP. For etype 23: `K = MD4(UTF-16LE(password))`, `ki = HMAC-MD5(K, usage=3 as 4-byte little-endian)`, `ke = HMAC-MD5(ki, checksum)`, plaintext = RC4(ke, ciphertext[16:]). The checksum is valid, and the `EncASRepPart` decodes to the normal TGT (`krbtgt/ad.forenpack.htb`, etype 23 session key, endtime 2024-09-13 00:13:02Z).

6. The LDAP traffic (389) after the bind is wrapped in GSS-API `wrap` tokens with flags `0x07` (sealed). The searches are encrypted with the LDAP service session key and cannot be read from the capture.

7. The endpoint `154.57.164.75:37815` accepts TCP but prints nothing on a plain netcat connection. It is an SMB service (Samba 4.19.6). Log in with the cracked credentials and list the shares:

   ```
   SMBConnection('ad.forenpack.htb', '154.57.164.75', sess_port=37815)
   login('aduser1', 'misskatie216', 'ad.forenpack.htb')
   ```

   The `flag` share contains `flag.txt` (69 bytes). Download it and read the flag.

## Sample output

Output of the documented commands (flag masked):

```
$ hashcat -m 18200 -a 0 asrep.hash rockyou.txt --potfile-path potfile -o cracked.txt
$ tail -c 120 cracked.txt
...c86fb21c15:misskatie216
```

```
$ python3 -I smb_read.py 154.57.164.75 37815
SHARE: 'flag' |
    FILE flag.txt 69
b'HTB{4uth_s3rver_r3sp0nce_r04st1ng!!_REDACTED}'
```

## Problems hit

- **No tshark or scapy.** The machine only has Python. A standard-library pcap reader (Ethernet/IPv4/TCP/UDP, reassembly by sequence number) was enough for a capture this small.
- **Retransmission artifact.** Several server streams contain a 6-byte all-zero segment that shares a sequence number with the real segment. Keeping the first segment seen drops the real data; the fix is to keep the longer payload for each sequence number.
- **LDAP is sealed.** The bind uses GSS-SPNEGO with Kerberos, and every later LDAP message is a GSS wrap token with the Sealed flag. The TGS for the LDAP service is not in the capture, so the LDAP content stays encrypted.
- **The endpoint is not a text service.** Netcat, an HTTP request and the password as text all get no reply. The port is SMB; the right tool is an SMB client with a custom port (`sess_port=37815`).
- **No MD4 in Python 3.15 `hashlib`.** OpenSSL on this machine no longer provides MD4. `pycryptodome` (`Crypto.Hash.MD4`) works for the verification step; hashcat does not need it.
- **RC4 key derivation for etype 23.** The key is not used directly as the RC4 key. impacket's `_RC4.decrypt(key, usage=3, ciphertext)` does the `ki`/`ke` derivation correctly.

## Defense

- Disable "Do not require Kerberos preauthentication" on every account. One account with this flag is enough for an offline roast.
- Use long, random passwords. `misskatie216` is in rockyou; a 20+ character password would not crack.
- Monitor Event ID 4768 for pre-authentication type 0 and alert on many such requests from one host.
- Prefer AES (etype 17/18) over RC4 (etype 23) for Kerberos, and disable RC4 where possible.
- Restrict SMB shares to the accounts and hosts that need them, and rotate the password immediately after a roast is suspected.

## Lessons

- An AS-REQ with no pre-authentication is visible in a capture even when the LDAP traffic is encrypted. Look for `padata` without `PA-ENC-TIMESTAMP` and an etype 23 AS-REP.
- Etype 23 AS-REP hashes are fast to crack offline. The hash is `$krb5asrep$23$user@REALM:<16-byte checksum hex>$<ciphertext hex>`.
- A port that accepts TCP and stays silent is a clue, not a dead end. Fingerprint the protocol (here SMB) instead of sending text.
- TCP reassembly in a pcap must handle retransmissions with different payload lengths; a naive "first segment wins" rule silently loses data.
