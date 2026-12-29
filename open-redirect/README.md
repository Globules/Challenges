# DOM Redirect Lab

Single-container Flask + Node.js training challenge based on a client-side redirect on the order status page.

## Run

```bash
docker build -t dom-open-redirect .
docker run --rm -p 80:80 -p 3000:3000 dom-open-redirect
```

## Access

- Store front: `http://127.0.0.1`
- Bot API: `http://127.0.0.1:3000`

## Challenge

The support widget can forward an order status page to a reviewer. The bot only accepts store-hosted order pages on port 80, then visits them with a `flag` cookie set for both `127.0.0.1` and `localhost`.

The order status page performs a redirect from `location.hash`, so a local solve can redirect the reviewer to the same host on another port:

```text
http://127.0.0.1/order-status?ref=CC-31472#https://webhook.site/d965dfa2-9cb0-4389-aaaa-49f5980a54d9
```

Bot behavior: when support receives an order-status URL containing a fragment, the bot follows the fragment target with an outbound POST request and includes the review cookie in the Cookie header.
