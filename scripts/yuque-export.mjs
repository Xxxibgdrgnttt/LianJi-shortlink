import fs from "node:fs/promises";
import path from "node:path";

const bookId = "42362836";
const baseUrl = "https://www.yuque.com/magestack/shortlink";
const debugPort = process.env.CODEX_CDP_PORT ?? "9223";
const outputDir = path.resolve(".cache/yuque");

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

function once(method, timeoutMs = 30000) {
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
    throw new Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
  }
  return result.result.value;
}

async function navigate(url) {
  const loaded = once("Page.loadEventFired");
  await send("Page.navigate", { url });
  await loaded;
}

function sleep(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

await send("Page.enable");
await send("Runtime.enable");
await navigate(baseUrl);
await sleep(1500);

const catalog = await evaluate(`(async () => {
  const response = await fetch("/api/docs?book_id=${bookId}");
  if (!response.ok) throw new Error("Failed to fetch catalog: " + response.status);
  return (await response.json()).data;
})()`);

const documents = [];
for (let index = 0; index < catalog.length; index += 1) {
  const item = catalog[index];
  const docUrl = `${baseUrl}/${item.slug}`;
  await navigate(docUrl);

  let content = null;
  for (let attempt = 0; attempt < 20; attempt += 1) {
    content = await evaluate(`(() => {
      const article = document.querySelector("article#content");
      const root = document.querySelector("#doc-reader-content");
      return {
        title: root?.querySelector("h1")?.innerText?.trim() ?? document.title,
        body: article?.innerText?.trim() ?? "",
        html: article?.innerHTML ?? "",
        url: location.href
      };
    })()`);
    if (content?.body) break;
    await sleep(300);
  }

  documents.push({
    id: item.id,
    slug: item.slug,
    description: item.description,
    wordCount: item.word_count,
    updatedAt: item.content_updated_at,
    ...content,
    title: content?.title || item.title,
  });
  process.stdout.write(`[${index + 1}/${catalog.length}] ${item.title}\n`);
}

await fs.mkdir(outputDir, { recursive: true });
await fs.writeFile(
  path.join(outputDir, "documents.json"),
  JSON.stringify(documents, null, 2),
  "utf8",
);

const markdown = documents
  .map((document) => [
    `# ${document.title}`,
    "",
    `- URL: ${document.url}`,
    `- Updated: ${document.updatedAt}`,
    `- Original word count: ${document.wordCount}`,
    "",
    document.body,
  ].join("\n"))
  .join("\n\n---\n\n");
await fs.writeFile(path.join(outputDir, "all-documents.md"), markdown, "utf8");

console.log(`Exported ${documents.length} documents to ${outputDir}`);
socket.close();
