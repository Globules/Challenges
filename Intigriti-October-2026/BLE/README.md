# BLE

A Halloween shopping-cart business-logic challenge for Intigriti.

## Story

Halloween Store appears every October with a limited collection of small-batch sweets. Its unique item, **The Midnight Collection**, costs €666.00.

The public seasonal code `NIGHT20` removes 20% of the original subtotal. Newsletter subscribers quietly receive `NEWS30`, a 30% first-order code, only after submitting an email address with a valid format.

The cart prevents the same promotion from being entered twice in a row, but it only remembers the most recently applied code. Alternating two valid codes bypasses the intended one-use restriction and stacks discounts until the order becomes free.

## Build and run

```bash
docker build -t ble .
docker run --rm -p 80:80 ble
```

Open the store at `http://127.0.0.1`.

Available routes:

```text
/
/store
/cart
/about
/product/<product-id>
```

Health check:

```bash
curl -fsS http://127.0.0.1/health
```

## One-shot solve

```bash
cd solve
./solve.sh http://127.0.0.1
```

## Intended solution

1. Add **The Midnight Collection** to the bag.
2. Notice the public `NIGHT20` promotion.
3. Subscribe to the footer newsletter with any correctly formatted email address. The confirmation message reveals `NEWS30` beneath the email field.
4. Applying either code twice consecutively is rejected.
5. Apply the following sequence:

```text
NIGHT20 → NEWS30 → NIGHT20 → NEWS30
```

6. Each application recalculates its advertised percentage against the original subtotal: `NIGHT20` removes €133.20 and `NEWS30` removes €199.80. Two of each accumulate to 100%, producing a €0.00 order.
7. Complete checkout to receive the flag.

Applied promotions have a **Remove** action. Removing a code deletes every occurrence of it and recalculates the last applied promotion, allowing the player to retry without creating another session. Cart items cannot be removed once added.

## Project structure

```text
BLE/
├── Dockerfile
├── flag.txt
├── README.md
├── solve/
│   └── solve.sh
└── src/
    ├── server.py
    └── static/
        ├── app.js
        ├── style.css
        └── images/
            ├── hero.png
            └── products.png
```

## Organizer notes

- Runtime: Python 3.12 standard library only.
- Container port: `80`.
- Sessions are stored in memory and reset with the container.
- The intentional business-logic error is isolated in `redeem_coupon()`.
- Change `flag.txt` before production deployment if another event flag is required.

Organizer flag:

```text
INTIGRITI{094638e6-ba2f-4c50-8bb4-41ced0d5debd}
```
