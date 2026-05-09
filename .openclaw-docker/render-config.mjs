import fs from "node:fs";

const templatePath = "/home/node/.openclaw/openclaw.template.json";
const outputPath = "/home/node/.openclaw/openclaw.json";
let content = fs.readFileSync(templatePath, "utf8");

for (const key of ["PACKY_API_KEY", "DEEPSEEK_API_KEY", "OPENCLAW_GATEWAY_TOKEN", "LITERATURE_BACKEND_URL"]) {
  content = content.replaceAll(`\${${key}}`, process.env[key] ?? "");
}

fs.writeFileSync(outputPath, content, "utf8");
