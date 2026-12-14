---
title: blockchain/distract-and-destroy
platform: HTB
event: challenge
category: blockchain
tags: [solidity, tx-origin, msg-sender, access-control, foundry]
status: solved
difficulty: 1
---

# blockchain/distract-and-destroy

**Flag:** `HTB{tx.0r1gin_REDACTED}`

**Difficulty:** 🌶️ (1/5)

**Solve script:** `artifacts/solve.py`, run as `python3 solve.py <target_ip> <target_port>`. It needs Foundry's `cast` on PATH.

## Summary

The challenge is a single boss monster, `Creature`, with 1000 life points. `Setup` deploys it with 10 wei and `isSolved()` returns true once the creature's balance is 0. The goal is to drain that balance.

`Creature.attack` only reduces `lifePoints` when the caller is "off balance": `tx.origin != msg.sender` and `msg.sender != aggro`. `aggro` is set to the first caller of `attack`. `loot()` pays out the whole balance but only after `lifePoints == 0`.

The bug is the mix of `tx.origin` and `msg.sender` in the damage check. A direct call from an EOA always has `tx.origin == msg.sender`, so it can never deal damage. A contract call from the same EOA has a different `msg.sender` and `tx.origin`, so it does deal damage. The player makes one direct call to claim `aggro`, then a contract call to deal 1000 damage in one go.

## Attack chain

1. The player calls `attack(0)` from their EOA. `aggro` becomes the player. No damage is dealt.
2. The player deploys a small `Attacker` contract that calls `attack(1000)` on the creature.
3. In that call `msg.sender` is the attacker contract and `tx.origin` is the player. Both checks pass, so `lifePoints` drops to 0.
4. The player calls `loot()` from the EOA. The creature's 10 wei balance goes to the player.
5. `isSolved()` returns true and `/flag` returns the flag.

## Code analysis

`src/blockchain_distract_and_destroy/Creature.sol`:

```solidity
function attack(uint256 _damage) external {
    if (aggro == address(0)) {
        aggro = msg.sender;
    }

    if (_isOffBalance() && aggro != msg.sender) {
        lifePoints -= _damage;
    } else {
        lifePoints -= 0;
    }
}

function _isOffBalance() private view returns (bool) {
    return tx.origin != msg.sender;
}
```

- `aggro = msg.sender` on the first call means the first caller is recorded as the creature's aggressor. Anyone who calls first becomes `aggro`.
- `_isOffBalance()` compares `tx.origin` with `msg.sender`. This is the value the exploit depends on. It is `false` for every direct EOA call, so a player cannot damage the creature directly. Any call through a contract makes it `true`.
- `lifePoints -= _damage` has no bounds check, but with `_damage` of 1000 and `lifePoints` of 1000 it lands exactly on 0. Solidity 0.8 checks overflow, so this is an underflow guard, not a bypass.

`loot()` does `require(lifePoints == 0)` and then sends `address(this).balance` to `msg.sender`. Once the creature is dead, anyone can drain it.

`Setup.sol` only checks `address(TARGET).balance == 0`, so draining the balance is enough.

## Steps

1. Fetch `/connection_info` for the player key, the creature address (`TargetAddress`) and the setup address (`setupAddress`). The endpoint is read-only.
2. Call `attack(0)` on the creature from the player EOA to claim `aggro`.
3. Deploy the `Attacker` contract with the creature address as its constructor argument. Its `hit()` function calls `attack(1000)` on the creature.
4. Call `hit()` on the attacker. This sets `lifePoints` to 0.
5. Call `loot()` on the creature from the player EOA to drain the balance.
6. Check `isSolved()` on the setup contract, then read `/flag`.

`artifacts/solve.py` runs steps 1 to 6. It embeds the compiled `Attacker` creation bytecode, so no local compile step is needed.

The `Attacker` contract used by the solver:

```solidity
contract Attacker {
    Creature public immutable TARGET;

    constructor(Creature _target) {
        TARGET = _target;
    }

    function hit() external {
        TARGET.attack(1000);
    }
}
```

## Sample output

Output of the documented solve command, with the flag masked. Paste the real output from running it; do not write it by hand.

```
$ python3 solve.py <target_ip> <target_port>
isSolved: true
HTB{tx.0r1gin_REDACTED}
```

## Problems hit

- **The `/flag` endpoint resets the chain.** It returns the flag and restarts the instance with a new player key and new addresses. Anything run against the old instance cannot be reused, so the solver must read `/connection_info` each time. The first solver run hit a new instance after I had already called `/flag` myself, which is why `aggro` was already set when it ran.
- **`cast send --create` argument order.** With `--create` placed before the flags, `cast` returned exit status 2. Moving `--create` to the end of the argument list fixed it.
- **Local compile.** Running `forge build` on the attacker needed a solc version that was not installed. The solver avoids this by embedding the creation bytecode.

## Defense

- **Do not use `tx.origin` for authorization or for "is this a contract" checks.** Any contract can relay a call from an EOA, so `tx.origin == msg.sender` does not prove the caller is an EOA. Use `msg.sender` for access control.
- **Do not use `tx.origin` to decide whether damage applies.** Here it was used as a gate on game logic. The check should only decide what the caller is allowed to do, not who is physically sending the transaction.
- **Do not let the first caller claim a privileged role.** `aggro` is set by whoever calls first. Set roles explicitly in the constructor or behind an access check.

## Lessons

- `tx.origin` and `msg.sender` differ whenever a contract sits between the EOA and the target. A check that depends on their difference can be triggered by any contract.
- Look for the conditions that make a branch true. The only way to reach the damage branch is through a contract, so the exploit is a single extra contract, not a complicated sequence.
- Read the reset endpoints before calling them. `/flag` restarts the instance, so the order of operations matters on live challenges.
