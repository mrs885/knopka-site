import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

function pageScript(file) {
  const html = fs.readFileSync(new URL(`../old_version/${file}`, import.meta.url), "utf8");
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.ok(scripts.length > 0, `${file} must contain an inline script`);
  return scripts.at(-1)[1];
}

async function runPage(file, { search, foundOnCall = Infinity, now = () => 0 }) {
  const timers = [];
  const retryButton = { href: "" };
  const redirects = [];
  let fetchCalls = 0;

  const location = {
    origin: "https://knopka.onlinedesk.online",
    search,
    get href() { return redirects.at(-1) ?? ""; },
    set href(value) { redirects.push(value); },
  };

  const context = vm.createContext({
    URL,
    URLSearchParams,
    Date: { now },
    window: { location },
    document: {
      getElementById(id) {
        assert.equal(id, "retry-btn");
        return retryButton;
      },
    },
    fetch: async () => ({
      async json() {
        fetchCalls += 1;
        return { found: fetchCalls >= foundOnCall };
      },
    }),
    setTimeout(callback) {
      timers.push(callback);
    },
  });

  vm.runInContext(pageScript(file), context, { filename: file });

  async function flush(limit = 20) {
    for (let i = 0; i < limit; i += 1) {
      await new Promise((resolve) => setImmediate(resolve));
      if (redirects.length > 0 || timers.length === 0) break;
      timers.shift()();
    }
    await new Promise((resolve) => setImmediate(resolve));
  }

  return { flush, redirects, retryButton, get fetchCalls() { return fetchCalls; } };
}

const query = "?device_id=DEVICE-1&api_base=https%3A%2F%2Fprod.onlinedesk.online";

{
  const page = await runPage("pending.html", { search: query, foundOnCall: 3 });
  await page.flush();
  assert.equal(page.fetchCalls, 3);
  assert.match(page.redirects.at(-1), /\/found\.html\?/);
  assert.match(page.redirects.at(-1), /device_id=DEVICE-1/);
  assert.match(page.redirects.at(-1), /api_base=https%3A%2F%2Fprod\.onlinedesk\.online/);
}

{
  const page = await runPage("pending.html", { search: "", foundOnCall: Infinity });
  await page.flush();
  assert.equal(page.fetchCalls, 0);
  assert.match(page.redirects.at(-1), /\/notfound\.html\?/);
}

{
  const page = await runPage("notfound.html", { search: query, foundOnCall: 3 });
  await page.flush();
  assert.equal(page.fetchCalls, 3);
  assert.match(page.redirects.at(-1), /\/found\.html\?/);
  assert.match(page.retryButton.href, /\/pending\.html\?/);
  assert.doesNotMatch(page.retryButton.href, /\/buy(?:\?|$)/);
}

console.log("Payment status flow OK: delayed success self-recovers without a second payment");
