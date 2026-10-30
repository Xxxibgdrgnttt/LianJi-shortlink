const [mode, url, password] = process.argv.slice(2);
const debugPort = process.env.CODEX_CDP_PORT ?? "9223";

if (!mode || !url) {
  console.error("Usage: node scripts/yuque-cdp.mjs <inspect|unlock> <url> [password]");
  process.exit(1);
}

const target = await fetch(
  `http://127.0.0.1:${debugPort}/json/new?${encodeURIComponent("about:blank")}`,
  { method: "PUT" },
).then((response) => response.json());

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, { once: true });
  socket.addEventListener("error", reject, { once: true });
});

let messageId = 0;
const pending = new Map();
const events = new Map();

socket.addEventListener("message", (event) => {
  const message = JSON.parse(event.data);
  if (message.id) {
    const handler = pending.get(message.id);
    if (!handler) return;
    pending.delete(message.id);
    if (message.error) handler.reject(new Error(message.error.message));
    else handler.resolve(message.result);
    return;
  }
  const handlers = events.get(message.method) ?? [];
  events.delete(message.method);
  handlers.forEach((handler) => handler(message.params));
});

function send(method, params = {}) {
  const id = ++messageId;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
  });
}

function once(method, timeoutMs = 20000) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error(`Timed out waiting for ${method}`)), timeoutMs);
    const handlers = events.get(method) ?? [];
    handlers.push((params) => {
      clearTimeout(timeout);
      resolve(params);
    });
    events.set(method, handlers);
  });
}

async function evaluate(expression) {
  const result = await send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.text);
  }
  return result.result.value;
}

await send("Page.enable");
await send("Runtime.enable");
const loaded = once("Page.loadEventFired");
const pageUrl = mode === "evaluate"
  ? (process.env.CODEX_PAGE_URL ?? "https://www.yuque.com/magestack/shortlink")
  : url;
await send("Page.navigate", { url: pageUrl });
await loaded;
await new Promise((resolve) => setTimeout(resolve, 3000));

if (mode === "inspect") {
  const state = await evaluate(`(() => ({
    title: document.title,
    url: location.href,
    body: document.body?.innerText ?? "",
    inputs: [...document.querySelectorAll("input")].map((input) => ({
      type: input.type,
      name: input.name,
      placeholder: input.placeholder,
      value: input.value,
      html: input.outerHTML,
      parentHtml: input.parentElement?.parentElement?.outerHTML.slice(0, 5000) ?? ""
    })),
    buttons: [...document.querySelectorAll("button")].map((button) => ({
      type: button.type,
      text: button.innerText,
      disabled: button.disabled
    })),
    forms: [...document.forms].map((form) => form.outerHTML.slice(0, 4000))
  }))()`);
  console.log(JSON.stringify(state, null, 2));
} else if (mode === "evaluate") {
  const value = await evaluate(url);
  console.log(JSON.stringify(value, null, 2));
} else if (mode === "unlock") {
  if (!password) {
    throw new Error("Unlock mode requires a password.");
  }
  const result = await evaluate(`(() => {
    const input = document.querySelector('input[type="password"]')
      ?? [...document.querySelectorAll("input")].find((item) => item.type !== "hidden");
    if (!input) return { ok: false, reason: "Password input not found" };
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
    setter.call(input, ${JSON.stringify(password)});
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    const buttons = [...document.querySelectorAll("button")];
    const button = buttons.find((item) => !item.disabled && /确认|进入|确定|提交/.test(item.innerText))
      ?? buttons.find((item) => !item.disabled && item.type === "submit")
      ?? buttons.find((item) => !item.disabled);
    if (button) button.click();
    else {
      input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, bubbles: true }));
      input.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter", code: "Enter", keyCode: 13, bubbles: true }));
    }
    return { ok: true, clicked: button?.innerText ?? "Enter" };
  })()`);
  await new Promise((resolve) => setTimeout(resolve, 5000));
  const state = await evaluate(`({
    title: document.title,
    url: location.href,
    body: document.body?.innerText ?? ""
  })`);
  console.log(JSON.stringify({ action: result, state }, null, 2));
} else {
  throw new Error(`Unknown mode: ${mode}`);
}

socket.close();
