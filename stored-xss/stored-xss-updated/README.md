# Stored XSS

A single-container Flask + Node.js lab.

## Layout

```text
.
├── Dockerfile
├── flag.txt
├── README.md
├── solve/
│   └── solve.sh
└── src/
    ├── app.py
    ├── requirements.txt
    ├── start.sh
    ├── bot/
    │   ├── bot.js
    │   └── package.json
    ├── static/
    │   ├── app.js
    │   └── style.css
    └── templates/
        ├── index.html
        └── review.html
```

## Run

```bash
docker build -t crumble-support-lab .
docker run --rm -p 5000:5000 -p 3000:3000 crumble-support-lab
```

## Access

- Store front: `http://localhost:5000`
- Admin bot API: `http://localhost:3000`
