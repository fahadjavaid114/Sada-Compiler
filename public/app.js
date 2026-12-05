const source = document.querySelector("#source");
const stdin = document.querySelector("#stdin");
const run = document.querySelector("#run");
const example = document.querySelector("#example");
const showBasics = document.querySelector("#show-basics");
const basics = document.querySelector("#basics");
const themeToggle = document.querySelector("#theme-toggle");
const status = document.querySelector("#status");
const result = document.querySelector("#result");
const phaseList = document.querySelector("#phase");

const phases = {
  output: "Nateeja",
  tokens: "Tokens",
  ast: "AST",
  tac: "TAC",
  optimized_tac: "Optimized TAC",
  cfg: "CFG",
  dag: "DAG",
  optimization: "Passes",
  llvm: "LLVM IR",
  target: "Target cost"
};
const buttons = {};
let selected = "output";
let data = null;

const themeKey = "sada-theme";

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeToggle.textContent = theme === "dark" ? "Light mode" : "Dark mode";
}

try {
  applyTheme(localStorage.getItem(themeKey) === "dark" ? "dark" : "light");
} catch {
  applyTheme("light");
}

themeToggle.addEventListener("click", () => {
  const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  applyTheme(theme);
  try {
    localStorage.setItem(themeKey, theme);
  } catch {
    // The toggle still works when the browser blocks storage.
  }
});

function message(text, error = false) {
  status.textContent = text;
  status.classList.toggle("error", error);
}

function render() {
  for (const [key, button] of Object.entries(buttons)) {
    button.setAttribute("aria-pressed", String(key === selected));
  }
  const value = data?.[selected];
  result.textContent = typeof value === "object" ? JSON.stringify(value, null, 2) : value ?? "";
  if (selected === "output" && data?.runtime_error) result.textContent = data.runtime_error;
}

for (const [key, title] of Object.entries(phases)) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = title;
  button.addEventListener("click", () => {
    selected = key;
    render();
  });
  buttons[key] = button;
  phaseList.append(button);
}
render();

async function loadExample() {
  example.disabled = true;
  try {
    const response = await fetch("/demo.sada");
    if (!response.ok) throw Error();
    source.value = await response.text();
    stdin.value = "19\n";
    data = null;
    selected = "output";
    render();
    message("Demo tayyar hai.");
  } catch {
    message("Demo load nahin hua.", true);
  } finally {
    example.disabled = false;
  }
}

async function compile() {
  run.disabled = true;
  example.disabled = true;
  message("Compile ho raha hai…");
  try {
    const response = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: source.value, stdin: stdin.value })
    });
    const payload = await response.json();
    if (!response.ok) throw Error(payload.error ?? "Compile request fail hui.");
    data = payload;
    selected = "output";
    if (payload.runtime_error) {
      message("Compile ho gaya. Chalte waqt error aaya.", true);
    } else {
      message("Compile aur run mukammal.");
    }
  } catch (error) {
    data = null;
    message(error.message || "Compile request fail hui.", true);
  } finally {
    run.disabled = false;
    example.disabled = false;
    render();
  }
}

example.addEventListener("click", loadExample);
showBasics.addEventListener("click", () => basics.showModal());
run.addEventListener("click", compile);
loadExample();
