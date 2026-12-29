const express = require("express");
const puppeteer = require("puppeteer-core");

const app = express();
app.use(express.json());

const PORT = 3000;
const REVIEW_PREFIX = "/review/";

function isAllowedReviewUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    const allowedHosts = new Set(["127.0.0.1", "localhost"]);
    return (
      parsed.protocol === "http:" &&
      allowedHosts.has(parsed.hostname) &&
      (parsed.port === "" || parsed.port === "80") &&
      parsed.pathname.startsWith(REVIEW_PREFIX)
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

  let browser;
  try {
    browser = await puppeteer.launch({
      executablePath: "/usr/bin/chromium",
      headless: "new",
      args: [
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu"
      ]
    });

    const page = await browser.newPage();
    await page.setCookie({
      name: "flag",
      value: "FLAG{a7f2c8e91b4d6a3f5e890124567f3b2c8d9e4a1f}",
      domain: "127.0.0.1",
      path: "/",
      httpOnly: false,
      secure: false
    });

    await page.goto(url, { waitUntil: "networkidle2", timeout: 10000 });
    await page.waitForTimeout(1800);

    res.json({ status: "visited" });
  } catch (error) {
    res.status(500).json({ status: "error", message: error.message });
  } finally {
    if (browser) {
      await browser.close();
    }
  }
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Admin bot listening on ${PORT}`);
});
