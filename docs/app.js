"use strict";

const form = document.getElementById("filters");
const list = document.getElementById("results");
const statusLine = document.getElementById("status");
let resources = [];

// All catalog text goes in through textContent, never as HTML.
function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function card(r) {
  const item = element("li");
  const heading = element("h2");
  if (/^https?:\/\//i.test(r.url)) {
    const link = element("a", r.title);
    link.href = r.url;
    heading.append(link);
  } else {
    heading.textContent = r.title;
  }
  item.append(heading);
  if (r.authors.length) item.append(element("p", r.authors.join(", "), "authors"));
  if (r.description) item.append(element("p", r.description));
  const tags = element("p", "", "tags");
  for (const value of [r.resource_type, r.license,
                       r.has_solutions ? "Has solutions" : "No solutions",
                       ...r.topics]) {
    tags.append(element("span", value));
  }
  item.append(tags);
  return item;
}

const same = (a, b) => a.toLowerCase() === b.toLowerCase();

function render() {
  const { text, topic, type, license, solutions } =
    Object.fromEntries(new FormData(form));
  const needle = text.trim().toLowerCase();
  const matches = resources.filter((r) =>
    (!needle || [r.title, r.description, ...r.authors, ...r.topics]
      .some((value) => value.toLowerCase().includes(needle))) &&
    (!topic || r.topics.some((t) => same(t, topic))) &&
    (!type || same(r.resource_type, type)) &&
    (!license || same(r.license, license)) &&
    (!solutions || String(r.has_solutions) === solutions));
  list.replaceChildren(...matches.map(card));
  statusLine.textContent = `${matches.length} of ${resources.length} resources`;
}

function fill(name, values) {
  const unique = new Map();
  for (const value of values) {
    const key = value.toLowerCase();
    if (!unique.has(key)) unique.set(key, value);
  }
  const sorted = [...unique.values()].sort((a, b) => a.localeCompare(b));
  form.elements[name].append(...sorted.map((v) => new Option(v, v)));
}

form.addEventListener("input", render);
form.addEventListener("submit", (event) => event.preventDefault());
// The reset event fires before the fields are cleared.
form.addEventListener("reset", () => setTimeout(render));

fetch("catalog.json", { cache: "no-cache" })
  .then((response) => {
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  })
  .then((data) => {
    resources = data;
    fill("topic", data.flatMap((r) => r.topics));
    fill("type", data.map((r) => r.resource_type));
    fill("license", data.map((r) => r.license));
    render();
  })
  .catch((error) => {
    statusLine.textContent = `Could not load the catalog (${error.message}).`;
  });
