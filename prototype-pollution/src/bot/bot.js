const express = require("express");
const puppeteer = require("puppeteer-core");

const app = express();
app.use(express.json());

const PORT = 3000;

function isAllowedUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    const allowedHosts = new Set(["127.0.0.1", "localhost"]);
    return (
      parsed.protocol === "http:" &&
      allowedHosts.has(parsed.hostname) &&
      (parsed.port === "" || parsed.port === "80")
    );
  } catch {
    return false;
  }
}

app.get("/", (_req, res) => {
  res.json({ status: "ok", service: "inventr-admin-bot" });
});

app.post("/visit", async (req, res) => {
  const { url } = req.body || {};
  if (!url || !isAllowedUrl(url)) {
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
      value: "FLAG{3e8f1a9d7b2c5e4f6a1023456789cdef0123ab456}",
      domain: "127.0.0.1",
      path: "/",
      httpOnly: false,
      secure: false
    });

    await page.goto(url, { waitUntil: "networkidle2", timeout: 10000 });
    await page.waitForTimeout(2000);

    res.json({ status: "visited" });
  } catch (err) {
    res.status(500).json({ status: "error", message: err.message });
  } finally {
    if (browser) await browser.close();
  }
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Admin bot listening on ${PORT}`);
});
