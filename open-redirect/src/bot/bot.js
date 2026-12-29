const express = require("express");
const fs = require("fs");

const app = express();
app.use(express.json());

const PORT = 3000;
const ALLOWED_PREFIX = "/order-status";

function isAllowedReviewUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    const allowedHosts = new Set(["127.0.0.1", "localhost"]);

    return (
      parsed.protocol === "http:" &&
      allowedHosts.has(parsed.hostname) &&
      (parsed.port === "" || parsed.port === "80") &&
      parsed.pathname.startsWith(ALLOWED_PREFIX)
    );
  } catch {
    return false;
  }
}

app.get("/", (_req, res) => {
  res.json({ status: "ok", service: "cookie-admin-bot" });
});

app.post("/visit", async (req, res) => {
  const { url } = req.body || {};

  if (!url || !isAllowedReviewUrl(url)) {
    return res.status(400).json({ status: "rejected" });
  }

  try {
    const parsed = new URL(url);
    const goto = parsed.hash.slice(1);

    if (!goto || !(goto.startsWith("https://") || goto.startsWith("http://"))) {
      return res.status(400).json({
        status: "rejected",
        message: "missing redirect target"
      });
    }

    const flag = fs.readFileSync("/app/flag.txt", "utf-8").trim();

    const response = await fetch(goto, {
      method: "POST",
      headers: {
        Cookie: `flag=${flag}`,
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "CrumbleCo-SupportBot/1.0"
      },
      body: `from=support-bot&source=${encodeURIComponent(url)}`,
      redirect: "follow"
    });

    res.json({
      status: "visited",
      target: goto,
      status_code: response.status
    });
  } catch (error) {
    res.status(500).json({
      status: "error",
      message: error.message
    });
  }
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Admin bot listening on ${PORT}`);
});
