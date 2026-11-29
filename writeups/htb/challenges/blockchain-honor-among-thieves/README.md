---
title: blockchain/honor-among-thieves
platform: HTB
event: challenge
category: blockchain
tags: [solidity, information-disclosure, on-chain-data, events, foundry]
status: solved
difficulty: 1
---

# blockchain/honor-among-thieves

**Flag:** `HTB{d0n7_REDACTED}`

**Difficulty:** 🌶️ (1/5)

**Solve script:** `artifacts/solve.py`, run as `python3 solve.py <target_ip> <target_port>`. It needs Foundry's `cast` on PATH.

## Summary

`Rivals.talk(bytes32 _key)` sets `solver = msg.sender` when the caller supplies a key that decrypts `encryptedFlag` into a value whose keccak hash equals `hashedFlag`. `Setup.isSolved(player)` returns true when `Rivals.solver()` is the player. So the goal is to become the solver.

The instance deployer simulates the rival group. It makes one `talk` call per block, and exactly one of those calls carries the right key. That call emits `Voice(5)` and sets `solver` to the rival. The transaction is public, so its calldata contains the key in the clear. Replaying the same key from the player address overwrites `solver` with the player.

## Attack chain

1. Read `/connection_info` for the player key, the player address, the target (`Rivals`) and the setup address.
2. Query `eth_getLogs` on the target for the `Voice(5)` event. Failures emit `Voice(block.timestamp % 5)`, which is always 0–4, so `Voice(5)` marks the one successful call.
3. Fetch that transaction with `eth_getTransactionByHash`. The last 32 bytes of its input are the `_key` argument.
4. Call `talk(_key)` from the player address. `solver` becomes the player.
5. `isSolved(player)` returns true and `/flag` returns the flag.

## Code analysis

`src/blockchain_honor_among_thieves/Rivals.sol`:

```solidity
bytes32 private encryptedFlag;
bytes32 private hashedFlag;
address public solver;

function talk(bytes32 _key) external {
    bytes32 _flag = _key ^ encryptedFlag;
    if (keccak256(abi.encode(_flag)) == hashedFlag) {
        solver = msg.sender;
        emit Voice(5);
    } else {
        emit Voice(block.timestamp % 5);
    }
}
```

- The check is a commit-and-reveal. `encryptedFlag` is the flag XOR the key, and `hashedFlag` is the keccak hash of the plaintext flag. To pass, the caller must supply the exact key. `keccak256` cannot be inverted, so the plaintext cannot be recovered from `hashedFlag` alone.
- `private` only restricts other contracts from reading the variable. It does not hide it from the chain. `encryptedFlag` and `hashedFlag` are readable with `eth_getStorageAt` at slots 0 and 1, but that does not reveal the key.
- `solver = msg.sender` is a plain assignment, not a one-time set. Anyone who calls `talk` with the correct key overwrites the current solver. This is why replaying the rival's key from the player address works even though `solver` is already set.
- The `else` branch emits `Voice(block.timestamp % 5)`. `block.timestamp % 5` is in 0–4, so `Voice(5)` is emitted only on success. The event is an unambiguous success marker, which makes the winning transaction easy to find.
- The leak is not in the contract. It is in how the instance is set up: the deployer runs the rival's `talk` calls as ordinary public transactions, so the successful key is broadcast in calldata and stored forever.

`Setup.sol` only exposes `TARGET` and `isSolved(address)`; it has no other logic.

## Steps

1. Read `/connection_info`.
2. Fetch logs for topic `Voice(uint256)` with severity `5` on the target.
3. Read the winning transaction and take the last 32 bytes of its input as the key.
4. Send `talk(key)` from the player address.
5. Check `isSolved(player)`, then read `/flag`.

`artifacts/solve.py` runs steps 1 to 5. It retries the log query for a few seconds in case the instance is still producing the rival's calls.

## Sample output

Output of the documented solve command, with the flag masked. Paste the real output from running it; do not write it by hand.

```
$ python3 solve.py <target_ip> <target_port>
key from rival tx: 0x8ecad5757b4e6d6ebf25a439598c18ea203cc141923ebe9efe92a2d40924fa71
isSolved: true
HTB{d0n7_REDACTED}
```

## Problems hit

- **The solver was already set on the first instance.** That is expected: the rival solved it during setup. `isSolved(player)` was still false, and the successful `talk` overwrites `solver`, so the key replay works.
- **The key changes per instance.** `/flag` resets the chain and the deployer picks a new `encryptedFlag` and key. The solver reads the logs every run instead of hard-coding a key.
- **`cast keccak` with no argument blocks on stdin.** It waits for input, so it hangs. Pass the value as an argument.

## Defense

- **Never put a secret in transaction calldata.** Everything sent to a chain, including the mempool, is public and permanent. A key revealed to call a contract is revealed to everyone.
- **Do not simulate a privileged actor on-chain with a real secret.** If a demo or setup step needs the key, perform it off-chain or with a throwaway key.
- **Treat all contract storage as public.** `private` and `internal` are visibility rules for Solidity, not confidentiality. Design commitments so the preimage is never broadcast.
- **Make the solver one-time or role-gated.** `solver = msg.sender` lets any holder of the key take the role. If the role must be unique, check it is unset first.

## Lessons

- On-chain data is public by default. A "rival" that acts on-chain leaks its inputs, which is exactly the scenario here.
- Events are a convenient oracle. A distinct success value (`Voice(5)` versus 0–4) makes the winning transaction trivial to locate.
- Solidity `private` hides state from contracts, not from observers. Read storage before assuming a variable is secret, but remember that a commitment still needs the preimage to be useful.
- A plain assignment can be overwritten. Check whether a privileged setter is one-time before concluding the role is locked.
