---
title: forensics/metaverse
platform: HTB
event: swisspost-cybersec
category: forensics
tags: [memory, volatility, windows, process-injection, metasploit, meterpreter, malfind]
status: solved
difficulty: 3
---

# Metaverse

**Flag:** answers only (5 questions, no HTB{...} flag)

**Difficulty:** 🌶️🌶️🌶️ (3/5)

**Solve script:** none (manual steps)

## Summary

The input is `memory_dump.elf` (6.4 GB), in a zip protected with the usual HTB forensics password (`hackthebox`). Despite the `.elf` extension the image is a Windows 10 19041 memory capture; it is an ELF core container (LiME-style) that Volatility 3 loads with `Elf64Layer` and the `WindowsIntel32e` memory layer.

A fake Chrome process, `ChromeX.exe` (PID 8812), runs from `C:\Users\developer\Downloads\`. It connects to `13.60.193.87` and injects a 200 KB payload into `svchost.exe` (PID 3904). The payload is a reflective DLL named `server.dll` with an appended Meterpreter stageless config pointing at `tcp://13.60.193.87:443`. The C2 framework is Metasploit (Meterpreter).

The five answers:

1. Suspicious process PID: **8812**.
2. Full path: **`C:\Users\developer\Downloads\ChromeX.exe`**.
3. Injected remote process PID: **3904**.
4. Target process name: **`svchost.exe`**.
5. C2 IP: **13.60.193.87**.

## Attack chain

1. `ChromeX.exe` (PID 8812) starts at 2024-09-04 14:18:07 from the user's Downloads folder. Its PDB path is `C:\Users\developer\source\repos\htb\x64\Release\htb.pdb`; it imports `ntdll!ZwOpenProcess` and `ws2_32`, and connects to `13.60.193.87:80`.
2. The loader opens `svchost.exe` (PID 3904) and injects a 200 KB reflective DLL into a `PAGE_EXECUTE_READWRITE` region at `0x23872f70000`.
3. The injected payload (`server.dll`) reads an appended config and connects to `tcp://13.60.193.87:443`.
4. The C2 framework is Metasploit: the config has the stageless Meterpreter layout (transport magic, expiration/interval, UUID, session GUID, `tcp://` URL), and the payload has the Meterpreter packet/transport strings (`PACKET TRANSMIT`, `PACKET RECEIVE`, `\\%s\pipe\%s`, `tcp://`, `GET`, `POST`).

## Code analysis

none (no source provided)

## Steps

1. Extract the archive:

   ```
   unzip -P hackthebox a21bac8e-36c2-4d4d-a9ef-8a8423f66f5d.zip -d src
   ```

2. Identify the dump and get the OS version. Volatility 3 downloads the `ntkrnlmp.pdb` symbols from the Microsoft symbol server on first run:

   ```
   vol -f src/memory_dump.elf windows.info
   ```

   `Major/Minor 15.19041`, `Is64Bit True`, `layer_name WindowsIntel32e`, `memory_layer Elf64Layer`, `SystemTime 2024-09-04 14:18:17+00:00`.

3. List processes and compare with `psscan`:

   ```
   vol -f src/memory_dump.elf windows.pslist
   vol -f src/memory_dump.elf windows.psscan
   ```

   `pslist` has no real `chrome.exe`; it has `ChromeX.exe` PID 8812 (PPID 4324, 3 threads, created 14:18:07). The PIDs found only by `psscan` are exited processes (`sppsvc.exe` 3912, `conhost.exe` 8352) or stale pool entries, not a hidden malware process.

4. Get the command line:

   ```
   vol -f src/memory_dump.elf windows.cmdline
   ```

   `8812 ChromeX.exe "C:\Users\developer\Downloads\ChromeX.exe"`.

5. Find injected memory:

   ```
   vol -f src/memory_dump.elf windows.malfind
   ```

   One hit: PID 3904 (`svchost.exe`), region `0x23872f70000-0x23872fa1fff`, `PAGE_EXECUTE_READWRITE`, `MZ header`. Dump it with `windows.malfind --pid 3904 --dump -o dump`.

6. Find the C2 connection:

   ```
   vol -f src/memory_dump.elf windows.netscan
   ```

   - PID 3904 (`svchost.exe`): `10.0.2.15:49755 -> 13.60.193.87:443 ESTABLISHED` (created 14:18:07).
   - PID 8812 (`ChromeX.exe`): `10.0.2.15:49754 -> 13.60.193.87:80 CLOSED`.

7. Analyze the dumped payload (200 KB). It is a PE named `server.dll` with a single ordinal export at RVA `0x6a4c`, a reflective loader (it scans backwards for `MZ`/`PE` and resolves imports with a ROR13 name hash). The config is appended at file offset `0x31000`:

   ```
   38 05 00 00 00 00 00 00   size / identifier (0x538)
   f0 b5 a2 56               transport magic 0x56a2b5f0
   80 3a 09 00               interval (0x00093a80)
   cc 0b c7 55 b9 8d 7c 4a 41 f5 40 f7 27 2d 2d e8   UUID (16 bytes)
   ca 9f 8b ed 3c d6 4b 88 b9 54 a3 50 ab 2a 8b 97   session GUID (16 bytes)
   74 00 63 00 70 00 3a 00 2f 00 2f 00 ...            "tcp://13.60.193.87:443"
   ```

   Strings in the payload: `PACKET TRANSMIT`, `PACKET RECEIVE`, `\\%s\pipe\%s`, `\\.\`, `tcp://`, `GET`, `POST`, `server.dll`, plus WinINET/WinHTTP, CryptoAPI AES and `mscoree.dll` imports.

8. Identify the framework. The payload has no literal `Metasploit` or `Meterpreter` string. The identification comes from the structure:

   - The config layout is the Meterpreter stageless payload config: identifier, transport magic, interval/expiration, UUID (16), session GUID (16), URL.
   - The code at `0x717e` compares the config magic with `0x0a2a1de0`, `0x56a2b5f0` and `0xea320efe` (Meterpreter transport magics). Our config carries `0x56a2b5f0`, which matches the `tcp://` URL.
   - The same memory image contains Windows Defender's Meterpreter signature (region `0xb7e2e80`): `metsrv.dll`, `\\.\pipe\%s`, `payload_uu...`, and the same `0xea320efe` magic. This confirms the constants belong to Meterpreter.

   The public writeup of this challenge reaches the same conclusion (Metasploit) after uploading the extracted payload to VirusTotal.

## Sample output

```
$ vol -f src/memory_dump.elf windows.pslist | grep -i chrom
8812	4324	ChromeX.exe	0x860fd4ddb0c0	3	-	1	False	2024-09-04 14:18:07.000000 UTC	N/A	Disabled

$ vol -f src/memory_dump.elf windows.cmdline | grep -i chrom
8812	ChromeX.exe	"C:\Users\developer\Downloads\ChromeX.exe"

$ vol -f src/memory_dump.elf windows.malfind | grep -A1 MZ
3904	svchost.exe	0x23872f70000	0x23872fa1fff	VadS	PAGE_EXECUTE_READWRITE	50	1	Disabled	MZ header
4d 5a 41 52 55 48 89 e5 48 83 ec 20 48 83 e4 f0 MZARUH..H.. H...

$ vol -f src/memory_dump.elf windows.netscan | grep 13.60.193.87
0x860fd40e9a20	TCPv4	10.0.2.15	49754	13.60.193.87	80	CLOSED	8812	ChromeX.exe	2024-09-04 14:18:07.000000 UTC
0x860fd4884010	TCPv4	10.0.2.15	49755	13.60.193.87	443	ESTABLISHED	3904	svchost.exe	2024-09-04 14:18:07.000000 UTC
```

Config at offset `0x31000` of the dumped payload:

```
38 05 00 00 00 00 00 00 f0 b5 a2 56 80 3a 09 00 cc 0b c7 55 b9 8d 7c 4a
41 f5 40 f7 27 2d 2d e8 ca 9f 8b ed 3c d6 4b 88 b9 54 a3 50 ab 2a 8b 97
74 00 63 00 70 00 3a 00 2f 00 2f 00 31 00 33 00 2e 00 36 00 30 00 2e 00
31 00 39 00 33 00 2e 00 38 00 37 00 3a 00 34 00 34 00 33 00
```

## Problems hit

- **ELF core instead of a raw dump.** The file starts with an ELF header. Volatility 3 handles it through `Elf64Layer`, but the first `banners` run takes a while and downloads the kernel symbols.
- **Hidden processes are a false lead.** `psscan` has four PIDs that `pslist` does not. Two are exited (`sppsvc.exe`, `conhost.exe`) and two are duplicate pool entries (`dllhost.exe`, `TextInputHost.exe`), so the suspicious process is the visible `ChromeX.exe`.
- **No `Metasploit` string.** The payload does not contain the framework name in clear. The identification relies on the Meterpreter stageless config layout and transport magic constants, cross-checked against the Defender signature in memory.
- **`malfind` dump option.** `-o` is a global Volatility option and must come before the plugin name; `vol ... windows.malfind --dump -o dir` fails. Use `vol -o dir -f ... windows.malfind --pid 3904 --dump`.

## Defense

- Detect `malfind`-style injected regions: a `PAGE_EXECUTE_READWRITE` private VAD with an `MZ` header in a system process such as `svchost.exe`.
- Alert on process creation where a process in a user Downloads folder spawns network connections and injects into system processes.
- Block outbound connections from workstations to unknown internet IPs on 80/443.
- Enable Credential Guard and LSA protection so a dumped payload cannot read credentials.
- Use EDR rules for Meterpreter reflective loaders and for `tcp://` C2 transport strings.

## Lessons

- A memory image named `.elf` can still be a Windows capture; check with `vol ... banners` or `windows.info`.
- `pslist` vs `psscan` differences are not always hidden malware. Check exit times and duplicate pool entries before calling a PID suspicious.
- `malfind` gives both the target PID and the payload in one step. Dump the region and analyze it offline.
- When the framework name is not a string in the payload, use the config layout and constants. Cross-checking against security product signatures in the same memory is a quick confirmation.
